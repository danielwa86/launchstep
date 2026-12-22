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
#define SEQ_NVIC_IPR   ((volatile u8  *)0xE000E400UL)
#define SEQ_TIM4_BIT   (1UL << 30)

// Give the HAL's 6-bit BCM LED matrix interrupts (TIM3 + SPI2 DMA) exclusive
// preemption priority 0. launchpad_pro.a enables NVIC_PriorityGroup_4 (16
// preemption levels) but leaves every IRQ at priority 0, so TIM4 (1 kHz
// app_timer_event) and I/O ISRs stall TIM3's 1.7-12us BCM bit-planes and
// cause visible LED flicker. All non-LED ISRs move together to priority 1,
// preserving their original mutual non-preemption.
static inline void seq_irq_prioritize_leds(void)
{
    SEQ_NVIC_IPR[14] = 0x00;    // DMA1_Channel4 (LED SPI RX)
    SEQ_NVIC_IPR[15] = 0x00;    // DMA1_Channel5 (LED SPI TX)
    SEQ_NVIC_IPR[29] = 0x00;    // TIM3 (LED BCM shutter)

    SEQ_NVIC_IPR[11] = 0x10;    // DMA1_Channel1 (ADC)
    SEQ_NVIC_IPR[19] = 0x10;    // USB_HP
    SEQ_NVIC_IPR[20] = 0x10;    // USB_LP (USB MIDI)
    SEQ_NVIC_IPR[23] = 0x10;    // EXTI9_5 (DIN cable detect)
    SEQ_NVIC_IPR[28] = 0x10;    // TIM2 (pad scan)
    SEQ_NVIC_IPR[30] = 0x10;    // TIM4 (app_timer_event)
    SEQ_NVIC_IPR[39] = 0x10;    // USART3 (DIN MIDI)
    __asm__ volatile("dsb\n\tisb" ::: "memory");
}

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

static inline void seq_irq_prioritize_leds(void)
{
}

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
