/* SPDX-License-Identifier: MIT
 * Pinstant port: trivial-element storage for the optional cheat tables.
 * No STL, exceptions or runtime initialisation is required.
 */
#ifndef PINSTANT_POD_ARRAY_H
#define PINSTANT_POD_ARRAY_H
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
template<class T> class PinPodArray {
    T *items;size_t count,capacity;
public:
    typedef T *iterator;
    constexpr PinPodArray():items(NULL),count(0),capacity(0){}
    ~PinPodArray(){free(items);}
    iterator begin(){return items;}
    iterator end(){return count?items+count:items;}
    T &operator[](size_t i){return items[i];}
    void clear(){free(items);items=NULL;count=capacity=0;}
    void push_back(const T &value){
        if(count==capacity){
            size_t next=capacity?capacity*2:8;
            if(next<capacity||next>SIZE_MAX/sizeof(T))abort();
            T *p=(T*)realloc(items,next*sizeof(T));if(!p)abort();items=p;capacity=next;
        }
        items[count++]=value;
    }
    void erase(iterator p){size_t index=p-items;if(index>=count)return;
        memmove(items+index,items+index+1,(count-index-1)*sizeof(T));count--;}
};
#endif
