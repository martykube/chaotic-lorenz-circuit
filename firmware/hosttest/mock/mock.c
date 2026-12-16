// Simulated Lorenz board behind the mock SDK. Commands on stdin, packets on stdout, the true reading index of
// every hold-line change on stderr. argv: 25 board numbers (see ../../../bench/fakeboard.py), random seed.
// Time is simulated: tud_task() advances it by a random amount, so switches land anywhere within a frame.
#include <math.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "mock.h"
adc_hw_t mock_adc; dma_hw_t mock_dma;
static double G[25];      // R[7] ohm, C[3] F, mult offsets[6], op-amp offsets[3], scales[2], nl, bow LSB, noise LSB, leak A
static double v[3] = {.4, -.3, 4}, phase[3], tnow;
static uint32_t pins, seed; static bool adc_on, irq_off, irq_pend[2]; static int cur; static uint64_t nread;
static struct { volatile uint16_t *base, *wr; uint32_t count, reload; } ch[2]; static void (*isr)(void);

static double rnd(void) { seed = seed * 1664525u + 1013904223u; return ((seed >> 8) + .5) / 16777216.0; }
static double gauss(void) { return sqrt(-2 * log(rnd())) * cos(6.283185307 * rnd()); }
static double nl(double a, double b) { return G[21] * a * (a * a / 100 - 1) * b / 10; }
static double rail(double x) { return x > 11 ? 11 : x < -11 ? -11 : x; }
static void deriv(const double *s, double *d) {
    const double *R = G, *C = G + 7, *o = G + 10, *oo = G + 16, *k = G + 19;
    double X = s[0], Y = s[1], Z = s[2];
    double w1 = rail(-(k[0] * (X + o[0]) * (Z + o[1]) / 10 + nl(X, Z)) + o[2]);
    double w2 = rail(k[1] * (X + o[3]) * (Y + o[4]) / 10 + nl(X, Y) + o[5]);
    double i[3] = {(X - oo[0]) / R[0] + (Y - oo[0]) / R[1], (X - oo[1]) / R[2] + (Y - oo[1]) / R[3] + (w1 - oo[1]) / R[4],
                   (Z - oo[2]) / R[5] + (w2 - oo[2]) / R[6]};
    for (int j = 0; j < 3; j++) d[j] = -((pins >> (5 + j) & 1 ? 0 : i[j]) + G[24]) / C[j];
}
static void ode(double dt) {
    int n = (int)ceil(dt / 1e-5); double h = dt / n, a[3], m[3], b[3];
    while (n--) { deriv(v, a); for (int j = 0; j < 3; j++) m[j] = v[j] + h / 2 * a[j];
                  deriv(m, b); for (int j = 0; j < 3; j++) v[j] = rail(v[j] + h * b[j]); }
    tnow += dt;
}
static uint16_t adc_read(int c) {
    double code = (2.5 * 13 / 23 * 1.2 - 0.2 * v[c]) / 3.3 * 4096 + G[22] * sin(v[c] / 11 * M_PI + phase[c]) + G[23] * gauss();
    return code < 0 ? 0 : code > 4095 ? 4095 : (uint16_t)code;
}
static void deliver(void) { if (!irq_off && (irq_pend[0] || irq_pend[1])) isr(); }
static void reading(void) {
    static int c; if (!nread) c = 0;
    ode((1 + mock_adc.div / 256.0) / 48e6);
    *ch[cur].wr++ = adc_read(c); c = (c + 1) % 3; nread++;
    mock_dma.ch[cur].transfer_count = --ch[cur].count;
    if (!ch[cur].count) { irq_pend[cur] = true; cur ^= 1; ch[cur].count = mock_dma.ch[cur].transfer_count = ch[cur].reload; deliver(); }
}
void tud_init(int p) { seed = strtoul(getenv("MOCK_SEED") ? getenv("MOCK_SEED") : "1", 0, 10); for (int j = 0; j < 3; j++) phase[j] = 6.283 * rnd(); }
__attribute__((constructor)) static void args(int argc, char **argv) {
    if (argc != 26) { fprintf(stderr, "need 25 board numbers\n"); exit(2); }
    for (int j = 0; j < 25; j++) G[j] = atof(argv[j + 1]);
}
static int eof;
void tud_task(void) {
    if (adc_on) { int n = rnd() < .02 ? 3000 * rnd() : 200 * rnd(); while (n-- > 0) reading(); }
    else { ode(1e-3); struct pollfd p = {0, POLLIN, 0}; if (!eof) poll(&p, 1, 20); }
}
// With interrupts off, sometimes let the ADC run on just past the end of the half-buffer: the hard case for a timestamp.
uint32_t save_and_disable_interrupts(void) {
    irq_off = true;
    if (adc_on) { uint32_t left = ch[cur].count; int n = left < 400 ? (int)left + 6 * rnd() : 3 * rnd(); while (n-- > 0) reading(); }
    return 0;
}
void restore_interrupts(uint32_t s) { irq_off = false; deliver(); }
void gpio_put_masked(uint32_t m, uint32_t x) { pins = (pins & ~m) | (x & m); fprintf(stderr, "PIN %u %llu\n", pins >> 5 & 7, adc_on ? (unsigned long long)nread : 0ull); }
void adc_run(bool on) { if (on && !adc_on) nread = 0; adc_on = on; }
void adc_set_clkdiv(float d) { mock_adc.div = (uint32_t)(d * 256 + .5f); }
int dma_claim_unused_channel(bool r) { static int n; return n++; }
void dma_channel_configure(int c, const dma_channel_config *f, volatile void *w, const volatile void *r, uint32_t n, bool t) { mock_dma.ch[c].al1_ctrl |= 1; ch[c].base = ch[c].wr = w; ch[c].count = ch[c].reload = mock_dma.ch[c].transfer_count = n; }
bool dma_channel_get_irq0_status(int c) { return irq_pend[c]; }
void dma_channel_acknowledge_irq0(int c) { irq_pend[c] = false; }
void dma_channel_start(int c) { cur = c; }
void dma_channel_set_write_addr(int c, volatile void *w, bool t) { ch[c].base = ch[c].wr = w; }
void dma_channel_set_trans_count(int c, uint32_t n, bool t) { ch[c].reload = n; if (c != cur) ch[c].count = n; }
void irq_set_exclusive_handler(int i, void (*f)(void)) { isr = f; }
absolute_time_t get_absolute_time(void) { return (uint64_t)(tnow * 1e6); } uint32_t to_ms_since_boot(absolute_time_t t) { return t / 1000; }
uint32_t time_us_32(void) { return (uint32_t)(tnow * 1e6) ^ seed; }
void pico_get_unique_board_id_string(char *s, unsigned n) { snprintf(s, n, "FA4E00000000BEEF"); }
void reset_usb_boot(uint32_t a, uint32_t b) { exit(0); }
bool tud_cdc_connected(void) { return !eof; }
static int peeked = -1;
uint32_t tud_cdc_available(void) {
    if (peeked >= 0) return 1;
    struct pollfd p = {0, POLLIN, 0};
    if (eof || poll(&p, 1, 0) <= 0) return 0;
    unsigned char c; if (read(0, &c, 1) != 1) { eof = 1; if (!adc_on) exit(0); return 0; }
    peeked = c; return 1;
}
int tud_cdc_read_char(void) { int c = peeked; peeked = -1; return c; }
uint32_t tud_cdc_write_available(void) { return 4096; }
uint32_t tud_cdc_write(const void *b, uint32_t n) { return fwrite(b, 1, n, stdout); }
void tud_cdc_write_flush(void) { fflush(stdout); static int n; if (eof && !adc_on && n++ > 3) exit(0); }
void adc_init(void) {} void adc_gpio_init(int p) {} void adc_fifo_drain(void) {} void adc_select_input(int c) {} void adc_set_round_robin(int m) {}
void adc_fifo_setup(bool a, bool b, int c, bool d, bool e) {} void dma_channel_abort(int c) { if (mock_dma.ch[c].al1_ctrl & 1) fprintf(stderr, "E5 channel %d stopped while enabled\n", c); }
dma_channel_config dma_channel_get_default_config(int c) { dma_channel_config x = {0}; return x; }
void channel_config_set_transfer_data_size(dma_channel_config *c, int s) {} void channel_config_set_read_increment(dma_channel_config *c, bool b) {}
void channel_config_set_write_increment(dma_channel_config *c, bool b) {} void channel_config_set_dreq(dma_channel_config *c, int d) {}
void channel_config_set_chain_to(dma_channel_config *c, int n) {} void dma_channel_set_irq0_enabled(int c, bool b) {} void irq_set_enabled(int i, bool b) {}
void gpio_init(int p) {} void gpio_init_mask(uint32_t m) {} void gpio_set_dir(int p, int d) {} void gpio_set_dir_out_masked(uint32_t m) {} void gpio_xor_mask(uint32_t m) {}
