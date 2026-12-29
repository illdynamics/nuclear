/* One read-only session over a supervisor-provided byte stream. */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <string.h>
#include <dirent.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdlib.h>
#include <errno.h>

static void count_entries(const char *path, const char *label) {
    DIR *d = opendir(path);
    if (!d) { printf("%s=unknown\n",label); return; }
    unsigned n=0;
    struct dirent *e;
    while ((errno=0, (e=readdir(d)))) {
        if (e->d_name[0] != '.' && ++n > 512) break;
    }
    if (errno) printf("%s=unknown\n",label);
    else if (e || n>512) printf("%s=limit\n",label);
    else printf("%s=%u\n",label,n);
    closedir(d);
}

static void battery(void) {
    DIR *d=opendir("/sys/class/power_supply");
    unsigned found=0, scanned=0;
    if (d) {
        struct dirent *e;
        while ((e=readdir(d)) && ++scanned<=64) {
            if (e->d_name[0]=='.') continue;
            int fd=openat(dirfd(d),e->d_name,O_DIRECTORY|O_RDONLY);
            if (fd<0) continue;
            char buf[32]={0};
            int f=openat(fd,"type",O_RDONLY);
            if (f>=0) {
                ssize_t n=read(f,buf,sizeof buf-1);
                close(f);
                if (n==8 && !memcmp(buf,"Battery\n",8)) {
                    f=openat(fd,"capacity",O_RDONLY);
                    if (f>=0) {
                        ssize_t len=read(f,buf,sizeof buf-1);
                        close(f);
                        if (len>=2 && len<=4 && buf[len-1]=='\n') {
                            buf[len-1]=0;
                            if (strspn(buf,"0123456789")==(size_t)len-1 &&
                                atoi(buf)<=100) {
                                printf("battery_pct=%d\n",atoi(buf));
                                ++found;
                            }
                        }
                    }
                }
            }
            close(fd);
        }
        closedir(d);
    }
    if (!found) puts("battery_pct=unknown");
}

static void dispatch(const char *s) {
    if (!strcmp(s,"info")) puts("version=0.2 mode=read-only trust=unknown");
    else if (!strcmp(s,"usb-status")) count_entries("/sys/class/udc","udc_entries");
    else if (!strcmp(s,"storage-list")) count_entries("/sys/class/block","block_entries");
    else if (!strcmp(s,"power-status")) battery();
    else if (!strcmp(s,"help")) puts("info usb-status storage-list power-status help quit");
    else puts("ERR denied");
}
int nd_console(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    puts("DOCTOR/0.2 READ_ONLY");
    char line[64];
    unsigned len=0, requests=0;
    int c;
    int bad=0, cr=0;
    for (unsigned bytes=0; bytes<8192 && (c=getchar())!=EOF; ++bytes) {
        if (c=='\n') {
            line[len]=0;
            if (bad || !len) puts("ERR invalid");
            else if (!strcmp(line,"quit")) { puts("BYE"); return 0; }
            else dispatch(line);
            puts(".");
            if (++requests>=128 || ferror(stdout)) return 0;
            len=0; bad=0; cr=0;
        } else if (cr) bad=1;
        else if (c=='\r') cr=1;
        else if (c<32 || c>126 || len>=sizeof line-1) bad=1;
        else line[len++]=(char)c;
    }
    return 0;
}
#ifndef NUCLEAR_LINKED
int main(void) { return nd_console(); }
#endif
