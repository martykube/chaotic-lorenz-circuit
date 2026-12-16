// Just enough of the Pico SDK to compile ../main.c on a PC against a simulated Lorenz board (mock.c).
#pragma once
#include <stdbool.h>
#include <stdint.h>
#define PICO_UNIQUE_BOARD_ID_SIZE_BYTES 8
#define GPIO_OUT 1
#define DMA_IRQ_0 10
#define DREQ_ADC 48
#define DMA_SIZE_16 1
#define DMA_CH0_CTRL_TRIG_EN_BITS 1u
static inline void hw_clear_bits(volatile uint32_t *r, uint32_t m) { *r &= ~m; }
typedef struct { int chain; } dma_channel_config;
typedef struct { volatile uint32_t div, fifo; } adc_hw_t;
typedef struct { struct { volatile uint32_t transfer_count, al1_ctrl; } ch[16]; } dma_hw_t;
extern adc_hw_t mock_adc; extern dma_hw_t mock_dma;
#define adc_hw (&mock_adc)
#define dma_hw (&mock_dma)
void adc_init(void); void adc_gpio_init(int); void adc_run(bool); void adc_fifo_drain(void); void adc_select_input(int);
void adc_set_round_robin(int); void adc_fifo_setup(bool, bool, int, bool, bool); void adc_set_clkdiv(float);
int dma_claim_unused_channel(bool); void dma_channel_abort(int); dma_channel_config dma_channel_get_default_config(int);
void channel_config_set_transfer_data_size(dma_channel_config *, int); void channel_config_set_read_increment(dma_channel_config *, bool);
void channel_config_set_write_increment(dma_channel_config *, bool); void channel_config_set_dreq(dma_channel_config *, int);
void channel_config_set_chain_to(dma_channel_config *, int);
void dma_channel_configure(int, const dma_channel_config *, volatile void *, const volatile void *, uint32_t, bool);
bool dma_channel_get_irq0_status(int); void dma_channel_acknowledge_irq0(int); void dma_channel_start(int);
void dma_channel_set_write_addr(int, volatile void *, bool); void dma_channel_set_trans_count(int, uint32_t, bool);
void dma_channel_set_irq0_enabled(int, bool); void irq_set_exclusive_handler(int, void (*)(void)); void irq_set_enabled(int, bool);
uint32_t save_and_disable_interrupts(void); void restore_interrupts(uint32_t);
void gpio_init(int); void gpio_init_mask(uint32_t); void gpio_set_dir(int, int); void gpio_set_dir_out_masked(uint32_t);
void gpio_put_masked(uint32_t, uint32_t); void gpio_xor_mask(uint32_t);
typedef uint64_t absolute_time_t; absolute_time_t get_absolute_time(void); uint32_t to_ms_since_boot(absolute_time_t); uint32_t time_us_32(void);
void reset_usb_boot(uint32_t, uint32_t); void pico_get_unique_board_id_string(char *, unsigned);
void tud_init(int); void tud_task(void); bool tud_cdc_connected(void); uint32_t tud_cdc_available(void); int tud_cdc_read_char(void);
uint32_t tud_cdc_write_available(void); uint32_t tud_cdc_write(const void *, uint32_t); void tud_cdc_write_flush(void);
