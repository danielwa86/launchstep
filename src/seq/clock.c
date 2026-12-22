#include "app.h"
#include "config.h"
#include "clock.h"
#include "engine.h"

#define EXT_PORT_NONE   0xFF
#define BRESENHAM_MOD   60000UL

static u16 s_bpm;
static u32 s_accum;             // Bresenham accumulator (BPM * PPQN per ms)

// countdown since the last external clock pulse; nonzero = an external
// clock is locked on s_ext_port and owns transport timing
static u16 s_ext_timeout_ms;
static u8 s_ext_port;

// candidate external clock tracking while unlocked (requires
// SEQ_EXT_LOCK_PULSES consecutive 0xF8 pulses on the same port within
// SEQ_EXT_LOCK_WINDOW_MS before claiming sync)
static u8 s_cand_port;
static u8 s_cand_pulses;
static u16 s_cand_window_ms;

// pending external transport (START / CONTINUE) received while unlocked;
// committed on the first matching 0xF8 on the same port so downbeat tick 0
// is never dropped while stray echoed START/CONTINUE alone cannot false-slave
static u8 s_transport_port;
static u8 s_pending_transport;
static u16 s_transport_ms;

// external pulses counted since the master's START (or since sync began),
// so the master's bar phase is known even while we're stopped
static u32 s_ext_count;

// last received Song Position Pointer, in MIDI beats (16ths), and
// whether one arrived since the last START/CONTINUE (a plain
// STOP/CONTINUE pair must resume in place, not seek)
static u16 s_spp;
static u8 s_spp_fresh;

// bar-quantized start pending (slaved only)
static u8 s_armed;

// nonzero once at least one idle 0xF8 pulse has been emitted while stopped
// so Play preserves unbroken 24 PPQN phase instead of injecting a short pulse
static u8 s_idle_clock_sent;

static void send_realtime(u8 status)
{
    (void)status;
#if SEQ_SEND_USB
    hal_send_midi(SEQ_USB_PORT, status, 0, 0);
#endif
#if SEQ_SEND_DIN
    hal_send_midi(DINMIDI, status, 0, 0);
#endif
}

static void start_internal(u8 preload_accum)
{
    u32 step = (u32)s_bpm * SEQ_PPQN;
    seq_engine_start();
    send_realtime(MIDISTART);
    if (preload_accum)
    {
        // no idle 0xF8 stream was active: pre-load accumulator so the very
        // next 1ms tick emits 0xF8 and fires step 0 (~1ms gap after 0xFA)
        s_accum = (step < BRESENHAM_MOD) ? (BRESENHAM_MOD - step) : 0;
    }
    s_idle_clock_sent = 0;
}

static void apply_ext_start(void)
{
    s_ext_count = 0;
    s_spp = 0;
    s_spp_fresh = 0;
    s_armed = 0;
    if (g_seq.playing)
    {
        seq_engine_stop();
    }
    seq_engine_start();
}

static void apply_ext_continue(void)
{
    s_armed = 0;

    // a plain STOP/CONTINUE pair means resume in place; only an
    // SPP received since then repositions us
    if (s_spp_fresh)
    {
        s_spp_fresh = 0;
        seq_engine_seek((u32)s_spp * (SEQ_PPQN / 4));
        s_ext_count = (u32)s_spp * (SEQ_PPQN / 4);
    }
    seq_engine_resume();
}

static void tick_external_pulse(void)
{
    // a pending quantized start fires on the master's "1"
    if (s_armed && (s_ext_count % SEQ_BAR_TICKS) == 0)
    {
        s_armed = 0;
        seq_engine_start();
    }

    if (g_seq.playing)
    {
        seq_engine_clock_tick();
    }
    ++s_ext_count;
}

void seq_clock_init(void)
{
    s_bpm = SEQ_DEFAULT_BPM;
    s_accum = 0;
    s_ext_timeout_ms = 0;
    s_ext_port = EXT_PORT_NONE;
    s_cand_port = EXT_PORT_NONE;
    s_cand_pulses = 0;
    s_cand_window_ms = 0;
    s_transport_port = EXT_PORT_NONE;
    s_pending_transport = 0;
    s_transport_ms = 0;
    s_ext_count = 0;
    s_spp = 0;
    s_spp_fresh = 0;
    s_armed = 0;
    s_idle_clock_sent = 0;
}

// halt everything the clock owns without a play-button press: used by the
// total reset. Sends MIDI STOP when we were driving the transport, and
// cancels any pending bar-quantized start or sync candidate state.
void seq_clock_halt(void)
{
    if (g_seq.playing && !s_ext_timeout_ms)
    {
        send_realtime(MIDISTOP);
    }
    s_armed = 0;
    s_accum = 0;
    s_spp = 0;
    s_spp_fresh = 0;
    s_cand_port = EXT_PORT_NONE;
    s_cand_pulses = 0;
    s_cand_window_ms = 0;
    s_transport_port = EXT_PORT_NONE;
    s_pending_transport = 0;
    s_transport_ms = 0;
    s_idle_clock_sent = 0;
}

void seq_clock_ms(void)
{
    if (s_cand_window_ms)
    {
        if (--s_cand_window_ms == 0)
        {
            s_cand_port = EXT_PORT_NONE;
            s_cand_pulses = 0;
        }
    }

    if (s_transport_ms)
    {
        if (--s_transport_ms == 0)
        {
            s_transport_port = EXT_PORT_NONE;
            s_pending_transport = 0;
        }
    }

    if (s_ext_timeout_ms)
    {
        if (--s_ext_timeout_ms == 0)
        {
            s_ext_port = EXT_PORT_NONE;
            s_ext_count = 0;
            s_accum = 0;
            s_idle_clock_sent = 0;
            if (s_armed)
            {
                // user pressed Play right as the master stopped: start
                // internal playback cleanly (no idle clock was running)
                s_armed = 0;
                start_internal(1);
            }
            else if (g_seq.playing)
            {
                // external clock lost: pause cleanly so sounding notes are
                // silenced and playback doesn't run away at the internal BPM
                seq_engine_pause();
            }
        }
        return;
    }

    if (g_seq.playing || SEQ_SEND_IDLE_CLOCK)
    {
        s_accum += (u32)s_bpm * SEQ_PPQN;
        while (s_accum >= BRESENHAM_MOD)
        {
            s_accum -= BRESENHAM_MOD;
            send_realtime(MIDITIMINGCLOCK);
            if (g_seq.playing)
            {
                seq_engine_clock_tick();
            }
            else
            {
                s_idle_clock_sent = 1;
            }
        }
    }
}

void seq_clock_toggle_play(void)
{
    if (s_armed)
    {
        s_armed = 0;                // cancel the pending start
        return;
    }

    if (g_seq.playing)
    {
        // send STOP before Note-Offs so DIN receivers don't wait behind
        // up to 24 Note-Off messages; never drive transports while slaved
        if (!s_ext_timeout_ms)
        {
            send_realtime(MIDISTOP);
        }
        seq_engine_stop();
    }
    else if (s_ext_timeout_ms)
    {
        // slaved: start on the master's next bar line
        s_armed = 1;
    }
    else
    {
        // preserve unbroken 24 PPQN phase when idle clock is already running
        start_internal(!SEQ_SEND_IDLE_CLOCK || !s_idle_clock_sent);
    }
}

void seq_clock_set_bpm(u16 bpm)
{
    if (bpm < SEQ_MIN_BPM)
    {
        bpm = SEQ_MIN_BPM;
    }
    if (bpm > SEQ_MAX_BPM)
    {
        bpm = SEQ_MAX_BPM;
    }
    s_bpm = bpm;
}

u16 seq_clock_get_bpm(void)
{
    return s_bpm;
}

u8 seq_clock_is_external(void)
{
    return s_ext_timeout_ms != 0;
}

u8 seq_clock_is_armed(void)
{
    return s_armed;
}

void seq_clock_midi_in(u8 port, u8 status, u8 d1, u8 d2)
{
    switch (status)
    {
        case MIDITIMINGCLOCK:
            if (s_ext_timeout_ms)
            {
                if (port != s_ext_port)
                {
                    break;
                }
                s_ext_timeout_ms = SEQ_EXT_CLOCK_TIMEOUT_MS;
                tick_external_pulse();
                break;
            }

            // unlocked: a pending START/CONTINUE on this same port plus its
            // first 0xF8 confirms an external master and fires tick 0 on the
            // exact downbeat without dropping a pulse
            if (s_pending_transport && s_transport_ms && port == s_transport_port)
            {
                u8 pending = s_pending_transport;
                u8 had_spp = s_spp_fresh;
                s_ext_port = port;
                s_ext_timeout_ms = SEQ_EXT_CLOCK_TIMEOUT_MS;
                s_idle_clock_sent = 0;
                s_cand_port = EXT_PORT_NONE;
                s_cand_pulses = 0;
                s_cand_window_ms = 0;
                s_transport_port = EXT_PORT_NONE;
                s_pending_transport = 0;
                s_transport_ms = 0;
                if (pending == MIDISTART)
                {
                    apply_ext_start();
                }
                else
                {
                    apply_ext_continue();
                    if (!had_spp)
                    {
                        s_ext_count = seq_engine_bar_tick();
                    }
                }
                tick_external_pulse();
                break;
            }

            // unlocked clock-only master: require SEQ_EXT_LOCK_PULSES
            // consecutive 0xF8 pulses on the same port within the window
            if (s_cand_window_ms && s_cand_port != EXT_PORT_NONE)
            {
                if (port != s_cand_port)
                {
                    break;
                }
                ++s_cand_pulses;
            }
            else
            {
                s_cand_port = port;
                s_cand_pulses = 1;
            }
            s_cand_window_ms = SEQ_EXT_LOCK_WINDOW_MS;

            if (s_cand_pulses >= SEQ_EXT_LOCK_PULSES)
            {
                s_ext_port = port;
                s_ext_timeout_ms = SEQ_EXT_CLOCK_TIMEOUT_MS;
                s_idle_clock_sent = 0;
                s_ext_count = 0;
                s_cand_port = EXT_PORT_NONE;
                s_cand_pulses = 0;
                s_cand_window_ms = 0;
                s_transport_port = EXT_PORT_NONE;
                s_pending_transport = 0;
                s_transport_ms = 0;
                tick_external_pulse();
            }
            break;

        case MIDISTART:
            if (s_ext_timeout_ms)
            {
                if (port != s_ext_port)
                {
                    break;
                }
                s_ext_timeout_ms = SEQ_EXT_CLOCK_TIMEOUT_MS;
                apply_ext_start();
            }
            else if (!s_transport_ms || port == s_transport_port ||
                     (s_cand_window_ms && port == s_cand_port))
            {
                s_transport_port = port;
                s_pending_transport = MIDISTART;
                s_transport_ms = SEQ_EXT_LOCK_WINDOW_MS;
            }
            break;

        case MIDICONTINUE:
            if (s_ext_timeout_ms)
            {
                if (port != s_ext_port)
                {
                    break;
                }
                s_ext_timeout_ms = SEQ_EXT_CLOCK_TIMEOUT_MS;
                apply_ext_continue();
            }
            else if (!s_transport_ms || port == s_transport_port ||
                     (s_cand_window_ms && port == s_cand_port))
            {
                s_transport_port = port;
                s_pending_transport = MIDICONTINUE;
                s_transport_ms = SEQ_EXT_LOCK_WINDOW_MS;
            }
            break;

        case MIDISTOP:
            if (s_ext_timeout_ms)
            {
                if (port != s_ext_port)
                {
                    break;
                }
                if (g_seq.playing)
                {
                    seq_engine_pause();     // freeze in place - CONTINUE resumes
                }
                s_armed = 0;
            }
            else if (s_transport_ms && port == s_transport_port)
            {
                s_transport_port = EXT_PORT_NONE;
                s_pending_transport = 0;
                s_transport_ms = 0;
            }
            break;

        case SONGPOSITIONPOINTER:
            if (s_ext_timeout_ms && port != s_ext_port)
            {
                break;
            }
            if (!s_ext_timeout_ms && s_transport_ms && port != s_transport_port)
            {
                break;
            }
            s_spp = (u16)(((u16)(d1 & 0x7F)) | ((u16)(d2 & 0x7F) << 7));
            s_spp_fresh = 1;
            break;

        default:
            break;
    }
}
