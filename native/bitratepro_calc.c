#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/dvb/dmx.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#define MAX_DEVS 16
#define MAX_PIDS 16
#define MAX_SLOTS 8
#define READ_BUF_SIZE 262144

static volatile sig_atomic_t g_stop = 0;

static void on_sig(int sig) {
	(void)sig;
	g_stop = 1;
}

static uint64_t now_ns(void) {
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static int list_demux(char devs[MAX_DEVS][64]) {
	int count = 0;
	for (int a = 0; a < 4 && count < MAX_DEVS; a++) {
		for (int d = 0; d < 8 && count < MAX_DEVS; d++) {
			char path[64];
			snprintf(path, sizeof(path), "/dev/dvb/adapter%d/demux%d", a, d);
			if (access(path, R_OK) == 0) {
				strncpy(devs[count], path, 63);
				devs[count][63] = '\0';
				count++;
			}
		}
	}
	return count;
}

static int open_single(const char *path, uint16_t pid, int out_mode, int buf_sz) {
	int fd = open(path, O_RDONLY | O_NONBLOCK);
	if (fd < 0)
		return -1;
	(void)ioctl(fd, DMX_SET_BUFFER_SIZE, (unsigned long)buf_sz);
	struct dmx_pes_filter_params p;
	memset(&p, 0, sizeof(p));
	p.pid = pid;
	p.input = DMX_IN_FRONTEND;
	p.output = (dmx_output_t)out_mode;
	p.pes_type = DMX_PES_OTHER;
	p.flags = DMX_IMMEDIATE_START;
	if (ioctl(fd, DMX_SET_PES_FILTER, &p) < 0) {
		close(fd);
		return -1;
	}
	return fd;
}

/* ==================== PERSISTENT SERVER MODE (0 zombies, 0 fork/zap) ==================== */

typedef struct {
	int active;
	int id;
	int is_multi;
	int fd;
	int buf_sz;
	int payload_only;
	uint64_t interval_ns;
	uint64_t cur_wait_ns;
	uint64_t t_last;
	uint64_t bytes;
	int got_data;
	int empty_ticks;
	int cur_mode;
	char cur_dev[64];
	int cidx;
	int ncands;
	int cand_dev[MAX_DEVS * 2];
	int cand_mode[MAX_DEVS * 2];
	uint16_t pids[MAX_PIDS];
	uint64_t counts[MAX_PIDS];
	int npids;
	size_t carry;
	uint8_t *pbuf;
} Slot;

static char g_devs[MAX_DEVS][64];
static int g_ndevs = 0;
static Slot g_slots[MAX_SLOTS];
static uint8_t g_shared_buf[READ_BUF_SIZE];

static void slot_close(Slot *sl) {
	if (sl->fd >= 0) {
		ioctl(sl->fd, DMX_STOP, 0);
		close(sl->fd);
		sl->fd = -1;
	}
	if (sl->pbuf) {
		free(sl->pbuf);
		sl->pbuf = NULL;
	}
	sl->active = 0;
	sl->carry = 0;
}

static Slot *slot_find(int id) {
	for (int i = 0; i < MAX_SLOTS; i++) {
		if (g_slots[i].active && g_slots[i].id == id)
			return &g_slots[i];
	}
	return NULL;
}

static Slot *slot_alloc(int id) {
	Slot *existing = slot_find(id);
	if (existing) {
		slot_close(existing);
		memset(existing, 0, sizeof(*existing));
		existing->fd = -1;
		return existing;
	}
	for (int i = 0; i < MAX_SLOTS; i++) {
		if (!g_slots[i].active) {
			memset(&g_slots[i], 0, sizeof(Slot));
			g_slots[i].fd = -1;
			return &g_slots[i];
		}
	}
	return NULL;
}

static int slot_open_next_single(Slot *sl) {
	while (sl->cidx < sl->ncands && sl->fd < 0) {
		int m = sl->cand_mode[sl->cidx];
		int bsz = (m == DMX_OUT_TAP && sl->buf_sz > 65536) ? 65536 : sl->buf_sz;
		const char *dpath = g_devs[sl->cand_dev[sl->cidx]];
		sl->fd = open_single(dpath, sl->pids[0], m, bsz);
		if (sl->fd >= 0) {
			sl->cur_mode = m;
			strncpy(sl->cur_dev, dpath, 63);
			sl->cur_dev[63] = '\0';
			sl->empty_ticks = 0;
			sl->t_last = now_ns();
			return 1;
		}
		sl->cidx++;
	}
	return 0;
}

static void handle_cmd(char *line) {
	char *tok = strtok(line, " \t\r\n");
	if (!tok)
		return;
	if (strcmp(tok, "QUIT") == 0) {
		g_stop = 1;
		return;
	}
	if (strcmp(tok, "DEL") == 0) {
		char *sid = strtok(NULL, " \t\r\n");
		if (sid) {
			Slot *sl = slot_find(atoi(sid));
			if (sl)
				slot_close(sl);
		}
		return;
	}
	if (strcmp(tok, "ADD") != 0)
		return;

	char *sid = strtok(NULL, " \t\r\n");
	char *mode = strtok(NULL, " \t\r\n");
	if (!sid || !mode)
		return;
	int id = atoi(sid);
	g_ndevs = list_demux(g_devs);
	if (g_ndevs <= 0) {
		printf("S %d ERR no_demux\n", id);
		fflush(stdout);
		return;
	}

	Slot *sl = slot_alloc(id);
	if (!sl) {
		printf("S %d ERR no_slot\n", id);
		fflush(stdout);
		return;
	}
	sl->id = id;
	sl->active = 1;
	strncpy(sl->cur_dev, "-", 63);

	if (strcmp(mode, "single") == 0) {
		char *spid = strtok(NULL, " \t\r\n");
		char *sint = strtok(NULL, " \t\r\n");
		char *sbuf = strtok(NULL, " \t\r\n");
		char *spay = strtok(NULL, " \t\r\n");
		if (!spid || !sint || !sbuf || !spay) {
			slot_close(sl);
			return;
		}
		sl->is_multi = 0;
		sl->pids[0] = (uint16_t)strtoul(spid, NULL, 0);
		sl->npids = 1;
		int ims = atoi(sint);
		if (ims < 250) ims = 250;
		sl->interval_ns = (uint64_t)ims * 1000000ULL;
		sl->cur_wait_ns = 250000000ULL;
		sl->buf_sz = atoi(sbuf);
		if (sl->buf_sz < 32768) sl->buf_sz = 32768;
		sl->payload_only = atoi(spay) != 0;
		for (int i = 0; i < g_ndevs; i++) {
			sl->cand_dev[sl->ncands] = i;
			sl->cand_mode[sl->ncands++] = DMX_OUT_TSDEMUX_TAP;
			sl->cand_dev[sl->ncands] = i;
			sl->cand_mode[sl->ncands++] = DMX_OUT_TAP;
		}
		if (!slot_open_next_single(sl)) {
			printf("S %d ERR open_failed\n", id);
			fflush(stdout);
			slot_close(sl);
		}
	} else if (strcmp(mode, "multi") == 0) {
		char *sint = strtok(NULL, " \t\r\n");
		char *sbuf = strtok(NULL, " \t\r\n");
		char *spay = strtok(NULL, " \t\r\n");
		if (!sint || !sbuf || !spay) {
			slot_close(sl);
			return;
		}
		sl->is_multi = 1;
		int ims = atoi(sint);
		if (ims < 250) ims = 250;
		sl->interval_ns = (uint64_t)ims * 1000000ULL;
		sl->cur_wait_ns = 250000000ULL;
		sl->buf_sz = atoi(sbuf);
		if (sl->buf_sz < 65536) sl->buf_sz = 65536;
		sl->payload_only = atoi(spay) != 0;
		char *sp;
		while ((sp = strtok(NULL, " \t\r\n")) != NULL && sl->npids < MAX_PIDS) {
			unsigned long pv = strtoul(sp, NULL, 0);
			if (pv < 0x1FFF) {
				sl->pids[sl->npids] = (uint16_t)pv;
				sl->counts[sl->npids] = 0;
				sl->npids++;
			}
		}
		if (sl->npids <= 0) {
			slot_close(sl);
			return;
		}
		for (int i = 0; i < g_ndevs; i++) {
			int fd = open_single(g_devs[i], sl->pids[0], DMX_OUT_TSDEMUX_TAP, sl->buf_sz);
			if (fd < 0)
				continue;
			int ok = 1;
			for (int j = 1; j < sl->npids; j++) {
				uint16_t ep = sl->pids[j];
				if (ioctl(fd, DMX_ADD_PID, &ep) < 0) {
					ok = 0;
					break;
				}
			}
			if (ok) {
				sl->fd = fd;
				strncpy(sl->cur_dev, g_devs[i], 63);
				sl->cur_dev[63] = '\0';
				break;
			}
			ioctl(fd, DMX_STOP, 0);
			close(fd);
		}
		if (sl->fd < 0) {
			printf("S %d ERR open_multi_failed\n", id);
			fflush(stdout);
			slot_close(sl);
			return;
		}
		sl->pbuf = (uint8_t *)malloc(READ_BUF_SIZE + 188);
		if (!sl->pbuf) {
			slot_close(sl);
			return;
		}
		sl->t_last = now_ns();
	} else {
		slot_close(sl);
	}
}

static int run_server(void) {
	for (int i = 0; i < MAX_SLOTS; i++) {
		g_slots[i].active = 0;
		g_slots[i].fd = -1;
	}
	int flags = fcntl(STDIN_FILENO, F_GETFL, 0);
	if (flags >= 0)
		fcntl(STDIN_FILENO, F_SETFL, flags | O_NONBLOCK);

	char cmd_buf[4096];
	size_t cmd_len = 0;

	while (!g_stop) {
		struct pollfd pfds[1 + MAX_SLOTS];
		int slot_map[1 + MAX_SLOTS];
		int nfds = 0;

		pfds[nfds].fd = STDIN_FILENO;
		pfds[nfds].events = POLLIN;
		pfds[nfds].revents = 0;
		slot_map[nfds] = -1;
		nfds++;

		for (int i = 0; i < MAX_SLOTS; i++) {
			if (g_slots[i].active && g_slots[i].fd >= 0) {
				pfds[nfds].fd = g_slots[i].fd;
				pfds[nfds].events = POLLIN;
				pfds[nfds].revents = 0;
				slot_map[nfds] = i;
				nfds++;
			}
		}

		int pr = poll(pfds, (nfds_t)nfds, nfds > 1 ? 50 : 500);
		if (pr > 0 && (pfds[0].revents & (POLLIN | POLLHUP | POLLERR))) {
			for (;;) {
				ssize_t n = read(STDIN_FILENO, cmd_buf + cmd_len, sizeof(cmd_buf) - 1 - cmd_len);
				if (n == 0) {
					g_stop = 1;
					break;
				}
				if (n < 0) {
					if (errno == EAGAIN || errno == EWOULDBLOCK)
						break;
					g_stop = 1;
					break;
				}
				cmd_len += (size_t)n;
				cmd_buf[cmd_len] = '\0';
				char *nl;
				while ((nl = strchr(cmd_buf, '\n')) != NULL) {
					*nl = '\0';
					handle_cmd(cmd_buf);
					size_t rem = cmd_len - (size_t)((nl + 1) - cmd_buf);
					if (rem > 0)
						memmove(cmd_buf, nl + 1, rem);
					cmd_len = rem;
					cmd_buf[cmd_len] = '\0';
				}
				if (cmd_len >= sizeof(cmd_buf) - 2)
					cmd_len = 0;
			}
		}
		if (g_stop)
			break;

		int got_any_data = 0;
		for (int k = 1; k < nfds; k++) {
			Slot *sl = &g_slots[slot_map[k]];
			if (!sl->active || sl->fd < 0)
				continue;
			if (pfds[k].revents & POLLIN) {
				if (!sl->is_multi) {
					for (;;) {
						ssize_t n = read(sl->fd, g_shared_buf, READ_BUF_SIZE);
						if (n <= 0)
							break;
						sl->bytes += (uint64_t)n;
						got_any_data = 1;
					}
				} else {
					for (;;) {
						ssize_t n = read(sl->fd, sl->pbuf + sl->carry, READ_BUF_SIZE);
						if (n <= 0)
							break;
						got_any_data = 1;
						size_t total = sl->carry + (size_t)n;
						size_t idx = 0;
						while (idx + 188 <= total) {
							if (sl->pbuf[idx] != 0x47) {
								idx++;
								continue;
							}
							uint16_t pid = (uint16_t)(((sl->pbuf[idx + 1] & 0x1F) << 8) | sl->pbuf[idx + 2]);
							for (int j = 0; j < sl->npids; j++) {
								if (sl->pids[j] == pid) {
									sl->counts[j] += 188;
									break;
								}
							}
							idx += 188;
						}
						sl->carry = total - idx;
						if (sl->carry > 0 && idx > 0)
							memmove(sl->pbuf, sl->pbuf + idx, sl->carry);
					}
				}
			}
		}

		uint64_t now = now_ns();
		for (int i = 0; i < MAX_SLOTS; i++) {
			Slot *sl = &g_slots[i];
			if (!sl->active || sl->fd < 0)
				continue;
			if (now - sl->t_last < sl->cur_wait_ns)
				continue;
			sl->cur_wait_ns = sl->interval_ns;
			double elapsed = (double)(now - sl->t_last) / 1e9;
			sl->t_last = now;
			if (!sl->is_multi) {
				uint64_t b = sl->bytes;
				sl->bytes = 0;
				if (b == 0) {
					sl->empty_ticks++;
					if (!sl->got_data && sl->empty_ticks >= 2 && sl->cidx + 1 < sl->ncands) {
						ioctl(sl->fd, DMX_STOP, 0);
						close(sl->fd);
						sl->fd = -1;
						sl->cidx++;
						if (!slot_open_next_single(sl)) {
							printf("S %d RATE 0 %s %s\n", sl->id, sl->cur_dev,
								sl->cur_mode == DMX_OUT_TSDEMUX_TAP ? "NATIVE-TSDEMUX_TAP" : "NATIVE-TAP");
							fflush(stdout);
							slot_close(sl);
						}
						continue;
					}
				} else {
					sl->empty_ticks = 0;
					sl->got_data = 1;
				}
				if (b > 0 || sl->got_data || sl->cidx + 1 >= sl->ncands) {
					double scale = (sl->cur_mode == DMX_OUT_TSDEMUX_TAP && sl->payload_only) ? (184.0 / 188.0) : 1.0;
					unsigned long kbps = (unsigned long)(((double)b * scale * 8.0) / (elapsed * 1000.0) + 0.5);
					const char *mname = (sl->cur_mode == DMX_OUT_TSDEMUX_TAP) ? "NATIVE-TSDEMUX_TAP" : "NATIVE-TAP";
					if (printf("S %d RATE %lu %s %s\n", sl->id, kbps, sl->cur_dev, mname) < 0 || fflush(stdout) != 0)
						g_stop = 1;
				}
			} else {
				double scale = sl->payload_only ? (184.0 / 188.0) : 1.0;
				printf("S %d MULTI", sl->id);
				for (int j = 0; j < sl->npids; j++) {
					unsigned long kbps = (unsigned long)(((double)sl->counts[j] * scale * 8.0) / (elapsed * 1000.0) + 0.5);
					printf(" %u:%lu", (unsigned)sl->pids[j], kbps);
					sl->counts[j] = 0;
				}
				if (printf(" | %s\n", sl->cur_dev) < 0 || fflush(stdout) != 0)
					g_stop = 1;
			}
		}

		if (got_any_data && !g_stop)
			usleep(50000);
	}

	for (int i = 0; i < MAX_SLOTS; i++)
		slot_close(&g_slots[i]);
	return 0;
}

/* ==================== LEGACY ONE-SHOT SINGLE / MULTI MODES ==================== */

static int run_single(int argc, char **argv) {
	if (argc < 6)
		return 2;
	uint16_t pid = (uint16_t)strtoul(argv[2], NULL, 0);
	int interval_ms = atoi(argv[3]);
	if (interval_ms < 250) interval_ms = 250;
	int buf_sz = atoi(argv[4]);
	if (buf_sz < 32768) buf_sz = 32768;
	int payload_only = atoi(argv[5]) != 0;

	char devs[MAX_DEVS][64];
	int ndevs = list_demux(devs);
	if (ndevs <= 0) {
		printf("ERR no_demux\n");
		fflush(stdout);
		return 1;
	}
	int cand_dev[MAX_DEVS * 2], cand_mode[MAX_DEVS * 2], ncands = 0;
	for (int i = 0; i < ndevs; i++) {
		cand_dev[ncands] = i; cand_mode[ncands++] = DMX_OUT_TSDEMUX_TAP;
		cand_dev[ncands] = i; cand_mode[ncands++] = DMX_OUT_TAP;
	}
	int cidx = 0, fd = -1, cur_mode = DMX_OUT_TSDEMUX_TAP, got_data = 0, empty_ticks = 0;
	const char *cur_dev = "-";
	while (cidx < ncands && fd < 0) {
		int m = cand_mode[cidx];
		int b = (m == DMX_OUT_TAP && buf_sz > 65536) ? 65536 : buf_sz;
		fd = open_single(devs[cand_dev[cidx]], pid, m, b);
		if (fd >= 0) { cur_mode = m; cur_dev = devs[cand_dev[cidx]]; break; }
		cidx++;
	}
	if (fd < 0) {
		printf("ERR open_failed\n");
		fflush(stdout);
		return 1;
	}
	uint64_t t_last = now_ns(), bytes = 0;
	uint64_t interval_ns = (uint64_t)interval_ms * 1000000ULL;
	uint64_t cur_wait_ns = 250000000ULL;
	while (!g_stop) {
		struct pollfd pfd = { fd, POLLIN, 0 };
		if (poll(&pfd, 1, 200) > 0 && (pfd.revents & POLLIN)) {
			for (;;) {
				ssize_t n = read(fd, g_shared_buf, READ_BUF_SIZE);
				if (n > 0) bytes += (uint64_t)n;
				else break;
			}
			usleep(50000);
		}
		uint64_t now = now_ns();
		if (now - t_last >= cur_wait_ns) {
			cur_wait_ns = interval_ns;
			double elapsed = (double)(now - t_last) / 1e9;
			uint64_t b = bytes; bytes = 0; t_last = now;
			if (b == 0) {
				empty_ticks++;
				if (!got_data && empty_ticks >= 2 && cidx + 1 < ncands) {
					ioctl(fd, DMX_STOP, 0); close(fd); fd = -1; cidx++; empty_ticks = 0;
					while (cidx < ncands && fd < 0) {
						int m = cand_mode[cidx];
						int bsz = (m == DMX_OUT_TAP && buf_sz > 65536) ? 65536 : buf_sz;
						fd = open_single(devs[cand_dev[cidx]], pid, m, bsz);
						if (fd >= 0) { cur_mode = m; cur_dev = devs[cand_dev[cidx]]; break; }
						cidx++;
					}
					if (fd < 0) break;
					continue;
				}
			} else { empty_ticks = 0; got_data = 1; }
			if (b > 0 || got_data || cidx + 1 >= ncands) {
				double scale = (cur_mode == DMX_OUT_TSDEMUX_TAP && payload_only) ? (184.0 / 188.0) : 1.0;
				unsigned long kbps = (unsigned long)(((double)b * scale * 8.0) / (elapsed * 1000.0) + 0.5);
				const char *mname = (cur_mode == DMX_OUT_TSDEMUX_TAP) ? "NATIVE-TSDEMUX_TAP" : "NATIVE-TAP";
				if (printf("RATE %lu %s %s\n", kbps, cur_dev, mname) < 0 || fflush(stdout) != 0) break;
			}
		}
	}
	if (fd >= 0) { ioctl(fd, DMX_STOP, 0); close(fd); }
	return 0;
}

static int run_multi(int argc, char **argv) {
	if (argc < 6)
		return 2;
	int interval_ms = atoi(argv[2]);
	if (interval_ms < 250) interval_ms = 250;
	int buf_sz = atoi(argv[3]);
	if (buf_sz < 65536) buf_sz = 65536;
	int payload_only = atoi(argv[4]) != 0;
	uint16_t pids[MAX_PIDS]; uint64_t counts[MAX_PIDS]; int npids = 0;
	for (int i = 5; i < argc && npids < MAX_PIDS; i++) {
		unsigned long p = strtoul(argv[i], NULL, 0);
		if (p < 0x1FFF) { pids[npids] = (uint16_t)p; counts[npids] = 0; npids++; }
	}
	if (npids <= 0) { printf("ERR no_pids\n"); fflush(stdout); return 1; }
	char devs[MAX_DEVS][64]; int ndevs = list_demux(devs); int fd = -1; const char *cur_dev = "-";
	for (int i = 0; i < ndevs; i++) {
		fd = open_single(devs[i], pids[0], DMX_OUT_TSDEMUX_TAP, buf_sz);
		if (fd < 0) continue;
		int ok = 1;
		for (int j = 1; j < npids; j++) {
			uint16_t ep = pids[j];
			if (ioctl(fd, DMX_ADD_PID, &ep) < 0) { ok = 0; break; }
		}
		if (ok) { cur_dev = devs[i]; break; }
		ioctl(fd, DMX_STOP, 0); close(fd); fd = -1;
	}
	if (fd < 0) { printf("ERR open_multi_failed\n"); fflush(stdout); return 1; }
	static uint8_t buf[READ_BUF_SIZE + 188]; size_t carry = 0;
	uint64_t t_last = now_ns(), interval_ns = (uint64_t)interval_ms * 1000000ULL, cur_wait_ns = 250000000ULL;
	double scale = payload_only ? (184.0 / 188.0) : 1.0;
	while (!g_stop) {
		struct pollfd pfd = { fd, POLLIN, 0 };
		if (poll(&pfd, 1, 200) > 0 && (pfd.revents & POLLIN)) {
			for (;;) {
				ssize_t n = read(fd, buf + carry, READ_BUF_SIZE);
				if (n <= 0) break;
				size_t total = carry + (size_t)n, idx = 0;
				while (idx + 188 <= total) {
					if (buf[idx] != 0x47) { idx++; continue; }
					uint16_t pid = (uint16_t)(((buf[idx + 1] & 0x1F) << 8) | buf[idx + 2]);
					for (int j = 0; j < npids; j++) { if (pids[j] == pid) { counts[j] += 188; break; } }
					idx += 188;
				}
				carry = total - idx;
				if (carry > 0 && idx > 0) memmove(buf, buf + idx, carry);
			}
			usleep(50000);
		}
		uint64_t now = now_ns();
		if (now - t_last >= cur_wait_ns) {
			cur_wait_ns = interval_ns;
			double elapsed = (double)(now - t_last) / 1e9; t_last = now;
			printf("MULTI");
			for (int j = 0; j < npids; j++) {
				unsigned long kbps = (unsigned long)(((double)counts[j] * scale * 8.0) / (elapsed * 1000.0) + 0.5);
				printf(" %u:%lu", (unsigned)pids[j], kbps); counts[j] = 0;
			}
			if (printf(" | %s\n", cur_dev) < 0 || fflush(stdout) != 0) break;
		}
	}
	ioctl(fd, DMX_STOP, 0); close(fd);
	return 0;
}

int main(int argc, char **argv) {
	signal(SIGTERM, on_sig);
	signal(SIGINT, on_sig);
	signal(SIGPIPE, on_sig);
	if (argc < 2) {
		fprintf(stderr, "usage: bitratepro_calc <server|single|multi> ...\n");
		return 2;
	}
	if (strcmp(argv[1], "server") == 0)
		return run_server();
	if (strcmp(argv[1], "single") == 0)
		return run_single(argc, argv);
	if (strcmp(argv[1], "multi") == 0)
		return run_multi(argc, argv);
	fprintf(stderr, "unknown mode: %s\n", argv[1]);
	return 2;
}
