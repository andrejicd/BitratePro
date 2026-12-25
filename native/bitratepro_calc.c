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

static int run_single(int argc, char **argv) {
	if (argc < 6) {
		fprintf(stderr, "usage: bitratepro_calc single <pid> <interval_ms> <buf_sz> <payload_only>\n");
		return 2;
	}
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

	int cand_dev[MAX_DEVS * 2];
	int cand_mode[MAX_DEVS * 2];
	int ncands = 0;
	for (int i = 0; i < ndevs; i++) {
		cand_dev[ncands] = i;
		cand_mode[ncands] = DMX_OUT_TSDEMUX_TAP;
		ncands++;
		cand_dev[ncands] = i;
		cand_mode[ncands] = DMX_OUT_TAP;
		ncands++;
	}

	static uint8_t buf[READ_BUF_SIZE];
	int cidx = 0;
	int fd = -1;
	int cur_mode = DMX_OUT_TSDEMUX_TAP;
	const char *cur_dev = "-";
	int got_data = 0;
	int empty_ticks = 0;

	while (cidx < ncands && fd < 0) {
		int m = cand_mode[cidx];
		int b = (m == DMX_OUT_TAP && buf_sz > 65536) ? 65536 : buf_sz;
		fd = open_single(devs[cand_dev[cidx]], pid, m, b);
		if (fd >= 0) {
			cur_mode = m;
			cur_dev = devs[cand_dev[cidx]];
			break;
		}
		cidx++;
	}
	if (fd < 0) {
		printf("ERR open_failed\n");
		fflush(stdout);
		return 1;
	}

	uint64_t t_last = now_ns();
	uint64_t bytes = 0;
	uint64_t interval_ns = (uint64_t)interval_ms * 1000000ULL;
	uint64_t cur_wait_ns = 250000000ULL;

	while (!g_stop) {
		struct pollfd pfd;
		pfd.fd = fd;
		pfd.events = POLLIN;
		pfd.revents = 0;
		int pr = poll(&pfd, 1, 200);
		if (pr > 0 && (pfd.revents & POLLIN)) {
			for (;;) {
				ssize_t n = read(fd, buf, sizeof(buf));
				if (n > 0) {
					bytes += (uint64_t)n;
				} else {
					break;
				}
			}
			usleep(50000);
		}
		uint64_t now = now_ns();
		if (now - t_last >= cur_wait_ns) {
			cur_wait_ns = interval_ns;
			double elapsed = (double)(now - t_last) / 1e9;
			uint64_t b = bytes;
			bytes = 0;
			t_last = now;
			if (b == 0) {
				empty_ticks++;
				if (!got_data && empty_ticks >= 2 && cidx + 1 < ncands) {
					ioctl(fd, DMX_STOP, 0);
					close(fd);
					fd = -1;
					cidx++;
					empty_ticks = 0;
					while (cidx < ncands && fd < 0) {
						int m = cand_mode[cidx];
						int bsz = (m == DMX_OUT_TAP && buf_sz > 65536) ? 65536 : buf_sz;
						fd = open_single(devs[cand_dev[cidx]], pid, m, bsz);
						if (fd >= 0) {
							cur_mode = m;
							cur_dev = devs[cand_dev[cidx]];
							break;
						}
						cidx++;
					}
					if (fd < 0) {
						printf("RATE 0 %s %s\n", cur_dev, cur_mode == DMX_OUT_TSDEMUX_TAP ? "NATIVE-TSDEMUX_TAP" : "NATIVE-TAP");
						fflush(stdout);
						break;
					}
					continue;
				}
			} else {
				empty_ticks = 0;
				got_data = 1;
			}
			if (b > 0 || got_data || cidx + 1 >= ncands) {
				double scale = (cur_mode == DMX_OUT_TSDEMUX_TAP && payload_only) ? (184.0 / 188.0) : 1.0;
				unsigned long kbps = (unsigned long)(((double)b * scale * 8.0) / (elapsed * 1000.0) + 0.5);
				const char *mname = (cur_mode == DMX_OUT_TSDEMUX_TAP) ? "NATIVE-TSDEMUX_TAP" : "NATIVE-TAP";
				if (printf("RATE %lu %s %s\n", kbps, cur_dev, mname) < 0 || fflush(stdout) != 0)
					break;
			}
		}
	}

	if (fd >= 0) {
		ioctl(fd, DMX_STOP, 0);
		close(fd);
	}
	return 0;
}

static int run_multi(int argc, char **argv) {
	if (argc < 6) {
		fprintf(stderr, "usage: bitratepro_calc multi <interval_ms> <buf_sz> <payload_only> <pid1> [pid2 ...]\n");
		return 2;
	}
	int interval_ms = atoi(argv[2]);
	if (interval_ms < 250) interval_ms = 250;
	int buf_sz = atoi(argv[3]);
	if (buf_sz < 65536) buf_sz = 65536;
	int payload_only = atoi(argv[4]) != 0;

	uint16_t pids[MAX_PIDS];
	uint64_t counts[MAX_PIDS];
	int npids = 0;
	for (int i = 5; i < argc && npids < MAX_PIDS; i++) {
		unsigned long p = strtoul(argv[i], NULL, 0);
		if (p < 0x1FFF) {
			pids[npids] = (uint16_t)p;
			counts[npids] = 0;
			npids++;
		}
	}
	if (npids <= 0) {
		printf("ERR no_pids\n");
		fflush(stdout);
		return 1;
	}

	char devs[MAX_DEVS][64];
	int ndevs = list_demux(devs);
	int fd = -1;
	const char *cur_dev = "-";
	for (int i = 0; i < ndevs; i++) {
		fd = open_single(devs[i], pids[0], DMX_OUT_TSDEMUX_TAP, buf_sz);
		if (fd < 0)
			continue;
		int ok = 1;
		for (int j = 1; j < npids; j++) {
			uint16_t ep = pids[j];
			if (ioctl(fd, DMX_ADD_PID, &ep) < 0) {
				ok = 0;
				break;
			}
		}
		if (ok) {
			cur_dev = devs[i];
			break;
		}
		ioctl(fd, DMX_STOP, 0);
		close(fd);
		fd = -1;
	}
	if (fd < 0) {
		printf("ERR open_multi_failed\n");
		fflush(stdout);
		return 1;
	}

	static uint8_t buf[READ_BUF_SIZE + 188];
	size_t carry = 0;
	uint64_t t_last = now_ns();
	uint64_t interval_ns = (uint64_t)interval_ms * 1000000ULL;
	uint64_t cur_wait_ns = 250000000ULL;
	double scale = payload_only ? (184.0 / 188.0) : 1.0;

	while (!g_stop) {
		struct pollfd pfd;
		pfd.fd = fd;
		pfd.events = POLLIN;
		pfd.revents = 0;
		int pr = poll(&pfd, 1, 200);
		if (pr > 0 && (pfd.revents & POLLIN)) {
			for (;;) {
				ssize_t n = read(fd, buf + carry, READ_BUF_SIZE);
				if (n <= 0)
					break;
				size_t total = carry + (size_t)n;
				size_t idx = 0;
				while (idx + 188 <= total) {
					if (buf[idx] != 0x47) {
						idx++;
						continue;
					}
					uint16_t pid = (uint16_t)(((buf[idx + 1] & 0x1F) << 8) | buf[idx + 2]);
					for (int j = 0; j < npids; j++) {
						if (pids[j] == pid) {
							counts[j] += 188;
							break;
						}
					}
					idx += 188;
				}
				carry = total - idx;
				if (carry > 0 && idx > 0)
					memmove(buf, buf + idx, carry);
			}
			usleep(50000);
		}
		uint64_t now = now_ns();
		if (now - t_last >= cur_wait_ns) {
			cur_wait_ns = interval_ns;
			double elapsed = (double)(now - t_last) / 1e9;
			t_last = now;
			printf("MULTI");
			for (int j = 0; j < npids; j++) {
				unsigned long kbps = (unsigned long)(((double)counts[j] * scale * 8.0) / (elapsed * 1000.0) + 0.5);
				printf(" %u:%lu", (unsigned)pids[j], kbps);
				counts[j] = 0;
			}
			if (printf(" | %s\n", cur_dev) < 0 || fflush(stdout) != 0)
				break;
		}
	}

	ioctl(fd, DMX_STOP, 0);
	close(fd);
	return 0;
}

int main(int argc, char **argv) {
	signal(SIGTERM, on_sig);
	signal(SIGINT, on_sig);
	signal(SIGPIPE, on_sig);
	if (argc < 2) {
		fprintf(stderr, "usage: bitratepro_calc <single|multi> ...\n");
		return 2;
	}
	if (strcmp(argv[1], "single") == 0)
		return run_single(argc, argv);
	if (strcmp(argv[1], "multi") == 0)
		return run_multi(argc, argv);
	fprintf(stderr, "unknown mode: %s\n", argv[1]);
	return 2;
}
