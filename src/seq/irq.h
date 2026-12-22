#ifndef SEQ_IRQ_H
#define SEQ_IRQ_H

#include "app_defs.h"

// ____________________________________________________________________________
//
// Concurrency guard between main() (Thread mode: surface/MIDI/aftertouch)
// and TIM4_IRQHandler (1 kHz timer ISR running app_timer_event()).
//
// Masking ONLY TIM4_IRQn (IRQ 30 on STM32F103RB, verified against
// launchpad_pro.a's vector table) prevents shared-state races and concurrent
// hal_send_midi() / hal_plot_led() calls while keeping USB, DIN UART, and
// LED/ADC DMA interrupts completely unmasked.
//
// Safe to nest: seq_irq_lock() returns whether TIM4 was previously enabled.
// ____________________________________________________________________________

#if defined(__arm__)

#define SEQ_NVIC_ISER0 (*(volatile u32 *)0xE000E100UL)
#define SEQ_NVIC_ICER0 (*(volatile u32 *)0xE000E180UL)
#define SEQ_TIM4_BIT   (1UL << 30)

static inline u32 seq_irq_lock(void)
{
    u32 was_enabled = SEQ_NVIC_ISER0 & SEQ_TIM4_BIT;

    if (was_enabled)
    {
        SEQ_NVIC_ICER0 = SEQ_TIM4_BIT;
        __asm__ volatile("dsb\n\tisb" ::: "memory");
    }
    return was_enabled;
}

static inline void seq_irq_unlock(u32 state)
{
    if (state)
    {
        __asm__ volatile("" ::: "memory");
        SEQ_NVIC_ISER0 = SEQ_TIM4_BIT;
    }
}

#else

static inline u32 seq_irq_lock(void)
{
    return 0;
}

static inline void seq_irq_unlock(u32 state)
{
    (void)state;
}

#endif

#endif
