/* SPDX-License-Identifier: MIT
 * Small libretro-common adapters using the SDK's ordinary FILE interface.
 * The kernel confines writes to the current game's save directory.
 */
#include <streams/file_stream.h>
#include <file/file_path.h>
#include <string/stdstring.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <limits.h>
struct RFILE {FILE *file;char *path;};
void filestream_vfs_init(const struct retro_vfs_interface_info *info){(void)info;}
RFILE *filestream_open(const char *path,unsigned mode,unsigned hints){
    (void)hints;if(!path)return NULL;
    const char *m=(mode&RETRO_VFS_FILE_ACCESS_WRITE)?((mode&RETRO_VFS_FILE_ACCESS_READ)?"r+b":"wb"):"rb";
    FILE *f=fopen(path,m);
    if(!f&&(mode&RETRO_VFS_FILE_ACCESS_WRITE)&&(mode&RETRO_VFS_FILE_ACCESS_READ))f=fopen(path,"w+b");
    if(!f)return NULL;RFILE *s=calloc(1,sizeof(*s));if(!s){fclose(f);return NULL;}
    s->file=f;size_t n=strlen(path)+1;s->path=malloc(n);if(!s->path){fclose(f);free(s);return NULL;}memcpy(s->path,path,n);return s;
}
int filestream_close(RFILE *s){if(!s)return -1;int result=fclose(s->file);free(s->path);free(s);return result;}
int64_t filestream_read(RFILE *s,void *p,int64_t n){if(!s||!p||n<0)return -1;size_t count=fread(p,1,(size_t)n,s->file);return ferror(s->file)?-1:(int64_t)count;}
int64_t filestream_write(RFILE *s,const void *p,int64_t n){if(!s||!p||n<0)return -1;size_t count=fwrite(p,1,(size_t)n,s->file);return ferror(s->file)?-1:(int64_t)count;}
int64_t filestream_tell(RFILE *s){return s?ftell(s->file):-1;}
int64_t filestream_seek(RFILE *s,int64_t off,int where){
    if(!s||off>LONG_MAX||off<LONG_MIN)return -1;
    int origin=where==RETRO_VFS_SEEK_POSITION_CURRENT?SEEK_CUR:where==RETRO_VFS_SEEK_POSITION_END?SEEK_END:SEEK_SET;
    return fseek(s->file,(long)off,origin)!=0?-1:ftell(s->file);
}
int64_t filestream_get_size(RFILE *s){if(!s)return -1;long at=ftell(s->file);if(at<0||fseek(s->file,0,SEEK_END))return -1;long n=ftell(s->file);fseek(s->file,at,SEEK_SET);return n;}
void filestream_rewind(RFILE *s){if(s)rewind(s->file);}
char *filestream_gets(RFILE *s,char *out,size_t n){return s&&n&&n<=INT_MAX?fgets(out,(int)n,s->file):NULL;}
int filestream_getc(RFILE *s){return s?fgetc(s->file):EOF;}
int filestream_eof(RFILE *s){return !s||feof(s->file);}
int filestream_error(RFILE *s){return !s||ferror(s->file);}
int filestream_flush(RFILE *s){return s?fflush(s->file):-1;}
const char *filestream_get_path(RFILE *s){return s?s->path:NULL;}
bool filestream_exists(const char *path){FILE *f=fopen(path,"rb");if(!f)return false;fclose(f);return true;}
int64_t filestream_read_file(const char *path,void **buf,int64_t *length){
    *buf=NULL;if(length)*length=-1;RFILE *s=filestream_open(path,RETRO_VFS_FILE_ACCESS_READ,0);if(!s)return 0;
    int64_t n=filestream_get_size(s);if(n<0||n>32*1024*1024){filestream_close(s);return 0;}
    void *p=malloc((size_t)n+1);if(!p){filestream_close(s);return 0;}
    if(filestream_read(s,p,n)!=n){free(p);filestream_close(s);return 0;}
    ((char*)p)[n]=0;filestream_close(s);*buf=p;if(length)*length=n;return 1;
}
bool filestream_write_file(const char *path,const void *buf,int64_t n){
    RFILE *s=filestream_open(path,RETRO_VFS_FILE_ACCESS_WRITE,0);if(!s)return false;
    bool ok=filestream_write(s,buf,n)==n;return filestream_close(s)==0&&ok;
}
bool path_is_valid(const char *path){return filestream_exists(path);}
const char *path_basename(const char *path){const char *p=path;for(const char *s=path;*s;s++)if(*s=='/'||*s=='\\')p=s+1;return p;}
const char *path_basename_nocompression(const char *path){return path_basename(path);}
const char *path_get_extension(const char *path){const char *p=strrchr(path_basename(path),'.');return p?p+1:"";}
char *path_remove_extension(char *path){char *p=strrchr((char*)path_basename(path),'.');if(!p)return NULL;*p=0;return path;}
bool path_is_absolute(const char *path){return path&&(*path=='/'||*path=='\\'||strchr(path,':'));}
size_t fill_pathname_join(char *out,const char *dir,const char *file,size_t n){
    if(!out||!n)return 0;if(!dir)dir="";if(!file)file="";
    size_t len=strlen(dir);int result=snprintf(out,n,"%s%s%s",dir,len&&dir[len-1]!='/'&&dir[len-1]!='\\'?"/":"",file);
    return result<0?0:(size_t)result;
}
void path_basedir(char *path){char *p=(char*)path_basename(path);if(p==path){if(*path){path[0]='.';path[1]='/';path[2]=0;}}else *p=0;}
void fill_pathname_resolve_relative(char *out,const char *reference,const char *path,size_t n){
    if(!out||!n)return;
    if(path_is_absolute(path)){snprintf(out,n,"%s",path);return;}
    char base[2048];snprintf(base,sizeof(base),"%s",reference?reference:"");path_basedir(base);fill_pathname_join(out,base,path,n);
}
char *string_trim_whitespace_right(char *const s){if(!s)return NULL;size_t n=strlen(s);while(n&&isspace((unsigned char)s[n-1]))s[--n]=0;return s;}
