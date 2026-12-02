#pragma once
#include "backend.hpp"
#include "mapping_v2.hpp"
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <cerrno>
#include <cstring>
#include <cstdlib>
#include <stdexcept>
#include <vector>
namespace p5 {
struct Fd {
    int v;
    ~Fd(){if(v>=0)close(v);}
};
inline sockaddr_un address() {
    sockaddr_un a{};a.sun_family=AF_UNIX;
    auto path=std::getenv("P5_SOCKET");
    if(!path || strlen(path)>=sizeof(a.sun_path))throw std::runtime_error("invalid local socket path");
    strcpy(a.sun_path,path);return a;
}
inline void transfer(int fd,void* data,size_t bytes,bool sending) {
    auto p=static_cast<char*>(data);
    while(bytes){
        ssize_t n=sending?send(fd,p,bytes,MSG_NOSIGNAL):recv(fd,p,bytes,0);
        if(n<0 && errno==EINTR)continue;
        if(n<=0)throw std::runtime_error("local GPU service transfer failed");
        p+=n;bytes-=size_t(n);
    }
}
template<class T> void put(int fd,const T* p,size_t n){transfer(fd,const_cast<T*>(p),n*sizeof(T),true);}
template<class T> void get(int fd,T* p,size_t n){transfer(fd,p,n*sizeof(T),false);}
template<class T> std::vector<T> input(int fd,size_t n){std::vector<T> v(n);get(fd,v.data(),n);return v;}
struct Shape {uint32_t contexts,n,j,c,k,pins,width,height,compact;uint64_t edges;};
}
