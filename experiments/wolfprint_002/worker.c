// Disposable fixture workload. Read one provisioned Ed25519 seed on stdin.
// Respond only to the supervisor's fixed-size challenge digests.
#include <openssl/evp.h>
#include <openssl/crypto.h>
#include <stddef.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

int main(int argc, char **argv) {
    unsigned char seed[32], digest[33], sig[64];
    struct sockaddr_un addr = {.sun_family = AF_UNIX};
    if (argc != 2 || strlen(argv[1]) >= sizeof(addr.sun_path) ||
        read(STDIN_FILENO, seed, sizeof(seed)) != sizeof(seed)) return 1;
    close(STDIN_FILENO);
    EVP_PKEY *key = EVP_PKEY_new_raw_private_key(EVP_PKEY_ED25519, NULL, seed, sizeof(seed));
    OPENSSL_cleanse(seed, sizeof(seed));
    if (!key) return 2;
    int fd = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    strcpy(addr.sun_path, argv[1]);
    if (fd < 0 || connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) return 3;
    ssize_t n;
    while ((n = recv(fd, digest, sizeof(digest), 0)) > 0) {
        size_t size = sizeof(sig);
        EVP_MD_CTX *ctx = EVP_MD_CTX_new();
        if (n != 32 || !ctx || EVP_DigestSignInit(ctx, NULL, NULL, NULL, key) != 1 ||
            EVP_DigestSign(ctx, sig, &size, digest, 32) != 1 || size != 64 ||
            send(fd, sig, size, 0) != 64) return 4;
        EVP_MD_CTX_free(ctx);
    }
    close(fd);
    EVP_PKEY_free(key);
    return n < 0;
}
