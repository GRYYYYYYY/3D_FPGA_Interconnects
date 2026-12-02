#include <stdio.h>
#include <time.h>
__attribute__((constructor)) static void report_start(void) {
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)==0)
        fprintf(stderr,"P5_NATIVE_LOADED_NS %lld\n",1000000000LL*t.tv_sec+t.tv_nsec);
}
