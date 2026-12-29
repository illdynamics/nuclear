/* Lab only. Use with an isolated serial console in a VM. */
#define _GNU_SOURCE
#include <sys/mount.h>
#include <sys/wait.h>
#include <sys/prctl.h>
#include <unistd.h>
#include <grp.h>
#include <fcntl.h>
#include <stdio.h>
#include <errno.h>
#include "supervisor.h"
int main(void) {
    if (getpid()!=1) return 1;
    int fd=open("/dev/console",O_RDWR|O_NOCTTY);
    if (fd<0) for (;;) pause();
    for (int i=0;i<3;i++) if (dup2(fd,i)<0) for (;;) pause();
    if (fd>2) close(fd);
    if (mount("sysfs","/sys","sysfs",MS_RDONLY|MS_NOSUID|MS_NOEXEC|MS_NODEV,NULL))
        puts("sysfs unavailable");
    unsigned failures=0;
    for (;;) {
        pid_t child=fork();
        if (!child) {
            if (setgroups(0,NULL) || setgid(65534) || setuid(65534) ||
                prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)) _exit(125);
            execl("/doctor-agent","doctor-agent",(char *)NULL);
            _exit(126);
        }
        int status=0;
        pid_t result=-1;
        if (child>0) {
            do { result=waitpid(child,&status,0); } while (result<0 && errno==EINTR);
        }
        if (result>0 && WIFEXITED(status) && WEXITSTATUS(status)==0) failures=0;
        else if (!nd_restart(++failures)) {
            puts("Diagnostic agent unavailable. Use the verified boot menu.");
            for (;;) pause();
        }
        sleep(2);
    }
}
