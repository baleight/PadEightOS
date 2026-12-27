/* nomi.c - le funzioni del browser che le parti per Internet delle app (../app/ID/motore.c) possono usare: libreria C, curl, hash e cifre di
 * OpenSSL, zlib, PNG, JPEG. Non finisce nel browser: ../desktop/moduli.py lo compila, legge come si chiamano davvero su quel processore
 * (su ARM "time" e' "__time64") e scrive nomi.h, la tabella nome -> indirizzo usata da app.h. Aggiungere va bene; togliere no: un'app
 * gia' pubblicata potrebbe averne bisogno. GPL v2. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <arpa/inet.h>
#include <ctype.h>
#include <curl/curl.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <netdb.h>
#include <openssl/evp.h>
#include <openssl/hmac.h>
#include <openssl/rand.h>
#include <png.h>
#include <poll.h>
#include <pthread.h>
#include <regex.h>
#include <setjmp.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <wchar.h>
#include <wctype.h>
#include <zlib.h>
/* dopo stdio.h */
#include <jpeglib.h>
#define P(x) (const void *)&x
#ifdef __arm__	/* conti che il Cortex-A8 non sa fare: li chiede il compilatore */
extern void
	__aeabi_idiv(void), __aeabi_uidiv(void), __aeabi_idivmod(void), __aeabi_uidivmod(void), __aeabi_ldivmod(void), __aeabi_uldivmod(void),
	__aeabi_l2d(void), __aeabi_ul2d(void), __aeabi_l2f(void), __aeabi_ul2f(void), __aeabi_d2lz(void), __aeabi_d2ulz(void), __aeabi_f2lz(void),
	__aeabi_f2ulz(void), __aeabi_llsl(void), __aeabi_llsr(void), __aeabi_lasr(void), __aeabi_memcpy(void), __aeabi_memcpy4(void), __aeabi_memcpy8(void),
	__aeabi_memmove(void), __aeabi_memmove4(void), __aeabi_memmove8(void), __aeabi_memset(void), __aeabi_memset4(void), __aeabi_memset8(void),
	__aeabi_memclr(void), __aeabi_memclr4(void), __aeabi_memclr8(void);
#endif

const void *const nomi[] = {
	/* stdio */
	P(stdin), P(stdout), P(stderr), P(fopen), P(fdopen), P(freopen), P(fclose), P(fflush), P(fread), P(fwrite), P(fgets), P(fputs), P(fgetc), P(fputc),
	P(getc), P(putc), P(getchar), P(putchar), P(puts), P(ungetc), P(getline), P(printf), P(fprintf), P(snprintf), P(sprintf), P(vfprintf), P(vsnprintf),
	P(sscanf), P(fscanf), P(fseek), P(ftell), P(rewind), P(feof), P(ferror), P(clearerr), P(fileno), P(setvbuf), P(perror), P(remove), P(rename),
	/* memoria e testo */
	P(malloc), P(calloc), P(realloc), P(free), P(memcpy), P(memmove), P(memset), P(memcmp), P(memchr), P(memrchr), P(memmem), P(strlen), P(strnlen),
	P(strcpy), P(strncpy), P(strcat), P(strncat), P(strcmp), P(strncmp), P(strcasecmp), P(strncasecmp), P(strchr), P(strrchr), P(strstr), P(strcasestr),
	P(strspn), P(strcspn), P(strpbrk), P(strtok), P(strtok_r), P(strsep), P(strdup), P(strndup), P(stpcpy), P(strchrnul),
	P(bcmp), P(strerror), P(strlcpy), P(strlcat),
	P(isalpha), P(isdigit), P(isalnum), P(isspace), P(isupper), P(islower), P(ispunct), P(isprint), P(isxdigit), P(toupper), P(tolower),
	P(atoi), P(atol), P(atoll), P(atof), P(strtol), P(strtoul), P(strtoll), P(strtoull), P(strtod), P(strtof), P(qsort), P(bsearch), P(abs), P(labs),
	P(rand), P(srand), P(rand_r), P(regcomp), P(regexec), P(regfree), P(regerror),
	/* sistema */
	P(__errno_location), P(getenv), P(setenv), P(unsetenv), P(exit), P(_exit), P(abort), P(atexit), P(system), P(open), P(close), P(read), P(write), P(pread), P(pwrite),
	P(lseek), P(dup), P(dup2), P(pipe), P(fcntl), P(ioctl), P(access), P(unlink), P(rmdir), P(mkdir), P(chdir), P(getcwd), P(link), P(symlink), P(readlink),
	P(realpath), P(chmod), P(umask), P(truncate), P(ftruncate), P(fsync), P(stat), P(fstat), P(lstat), P(utimensat), P(opendir), P(readdir), P(closedir),
	P(mkstemp), P(mmap), P(munmap), P(msync), P(fork), P(execv), P(execve), P(execvp), P(waitpid), P(kill), P(getpid), P(getppid), P(signal), P(sigaction),
	P(sigemptyset), P(sigaddset), P(sigprocmask), P(alarm), P(sleep), P(usleep), P(nanosleep), P(poll), P(select), P(isatty), P(getuid), P(sysconf),
	
#ifdef __GLIBC__
	P(_setjmp),
#endif
	P(setjmp), P(longjmp), P(pthread_create), P(pthread_join), P(pthread_mutex_lock), P(pthread_mutex_unlock), P(pthread_mutex_init),
	/* ora */
	P(time), P(gettimeofday), P(clock_gettime), P(clock_settime), P(gmtime), P(gmtime_r), P(localtime), P(localtime_r), P(mktime), P(timegm), P(strftime), P(strptime), P(difftime),
	/* rete */
	P(socket), P(connect), P(bind), P(listen), P(accept), P(shutdown), P(send), P(recv), P(sendto), P(recvfrom), P(setsockopt), P(getsockopt), P(getsockname),
	P(getpeername), P(socketpair), P(getaddrinfo), P(freeaddrinfo), P(gai_strerror), P(inet_pton), P(inet_ntop), P(htons), P(htonl), P(ntohs), P(ntohl),
	/* conti */
	P(sin), P(cos), P(tan), P(asin), P(acos), P(atan), P(atan2), P(sinh), P(cosh), P(tanh), P(asinh), P(exp), P(log), P(log2), P(log10), P(pow), P(sqrt), P(hypot),
	P(floor), P(ceil), P(round), P(trunc), P(fmod), P(fabs), P(lround), P(sinf), P(cosf), P(atan2f), P(sqrtf), P(floorf), P(ceilf), P(powf), P(expf), P(logf),
	/* caratteri larghi */
	P(mbrtowc), P(wcrtomb), P(towlower), P(towupper), P(iswalpha),
	/* curl */
	P(curl_global_init), P(curl_easy_init), P(curl_easy_setopt), P(curl_easy_perform), P(curl_easy_getinfo), P(curl_easy_cleanup), P(curl_easy_reset), P(curl_easy_strerror),
	P(curl_easy_escape), P(curl_easy_unescape), P(curl_free), P(curl_easy_send), P(curl_easy_recv), P(curl_easy_pause), P(curl_slist_append), P(curl_slist_free_all), P(curl_getdate),
	P(curl_multi_init), P(curl_multi_add_handle), P(curl_multi_remove_handle), P(curl_multi_perform), P(curl_multi_wait), P(curl_multi_info_read), P(curl_multi_cleanup),
	P(curl_mime_init), P(curl_mime_addpart), P(curl_mime_name), P(curl_mime_data), P(curl_mime_filedata), P(curl_mime_filename), P(curl_mime_type), P(curl_mime_free),
	/* OpenSSL */
	P(EVP_MD_CTX_new), P(EVP_MD_CTX_free), P(EVP_DigestInit_ex), P(EVP_DigestUpdate), P(EVP_DigestFinal_ex), P(EVP_Digest), P(EVP_md5), P(EVP_sha1), P(EVP_sha256), P(EVP_sha512), P(HMAC),
	P(EVP_CIPHER_CTX_new), P(EVP_CIPHER_CTX_free), P(EVP_EncryptInit_ex), P(EVP_EncryptUpdate), P(EVP_EncryptFinal_ex), P(EVP_DecryptInit_ex), P(EVP_DecryptUpdate), P(EVP_DecryptFinal_ex),
	P(EVP_aes_128_cbc), P(EVP_aes_256_cbc), P(EVP_aes_256_gcm), P(EVP_CIPHER_CTX_ctrl), P(PKCS5_PBKDF2_HMAC), P(EVP_EncodeBlock), P(EVP_DecodeBlock), P(RAND_bytes),
	/* zlib */
	P(inflateInit_), P(inflateInit2_), P(inflate), P(inflateEnd), P(inflateReset), P(deflateInit_), P(deflateInit2_), P(deflate), P(deflateEnd), P(compress2), P(compressBound), P(uncompress),
	P(crc32), P(adler32), P(gzopen), P(gzread), P(gzwrite), P(gzgets), P(gzclose),
#ifdef __arm__
	P(__aeabi_idiv), P(__aeabi_uidiv), P(__aeabi_idivmod), P(__aeabi_uidivmod), P(__aeabi_ldivmod), P(__aeabi_uldivmod), P(__aeabi_l2d), P(__aeabi_ul2d),
	P(__aeabi_l2f), P(__aeabi_ul2f), P(__aeabi_d2lz), P(__aeabi_d2ulz), P(__aeabi_f2lz), P(__aeabi_f2ulz), P(__aeabi_llsl), P(__aeabi_llsr),
	P(__aeabi_lasr), P(__aeabi_memcpy), P(__aeabi_memcpy4), P(__aeabi_memcpy8), P(__aeabi_memmove), P(__aeabi_memmove4), P(__aeabi_memmove8),
	P(__aeabi_memset), P(__aeabi_memset4), P(__aeabi_memset8), P(__aeabi_memclr), P(__aeabi_memclr4), P(__aeabi_memclr8),
#endif
	/* PNG e JPEG */
	P(png_image_begin_read_from_memory), P(png_image_begin_read_from_file), P(png_image_finish_read), P(png_image_free), P(png_image_write_to_file), P(png_sig_cmp),
	P(jpeg_std_error), P(jpeg_CreateDecompress), P(jpeg_destroy_decompress), P(jpeg_mem_src), P(jpeg_read_header), P(jpeg_start_decompress), P(jpeg_read_scanlines), P(jpeg_finish_decompress),
	P(jpeg_calc_output_dimensions), P(jpeg_resync_to_restart),
};
