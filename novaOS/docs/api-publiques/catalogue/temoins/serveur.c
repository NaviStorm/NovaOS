#include <pthread.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static void *serve(void *argument) {
    int socket_fd = *(int *)argument;
    char request;
    if (recv(socket_fd, &request, 1, 0) == 1 && request == 'q')
        (void)send(socket_fd, "r", 1, 0);
    shutdown(socket_fd, SHUT_WR);
    return NULL;
}

int main(void) {
    int pair[2];
    pthread_t worker;
    struct timespec start;
    char reply = 0;
    if (clock_gettime(CLOCK_MONOTONIC, &start) || socketpair(AF_UNIX, SOCK_STREAM, 0, pair))
        return 1;
    if (pthread_create(&worker, NULL, serve, &pair[1])) {
        close(pair[0]);
        close(pair[1]);
        return 2;
    }
    int sent = send(pair[0], "q", 1, 0) == 1;
    shutdown(pair[0], SHUT_WR);
    int received = recv(pair[0], &reply, 1, 0) == 1;
    int joined = pthread_join(worker, NULL);
    close(pair[0]);
    close(pair[1]);
    return sent && received && reply == 'r' && joined == 0 ? 0 : 3;
}
