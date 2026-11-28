#ifndef SOCKETLISTENER_H
#define SOCKETLISTENER_H

#include <sys/socket.h>
#include <netinet/in.h>
#include <cstring>
#include <unistd.h>
#include <string>
#include <stdexcept>

/**
 * @brief Класс для управления UDP-сокетом и приёма данных.
 * 
 * Инкапсулирует создание сокета, привязку к порту, приём данных
 * и корректное закрытие.
 */
class UDPSocketListener {
public:
    /**
     * @brief Конструктор – задаёт порт, но не создаёт сокет.
     * @param port номер порта для привязки (по умолчанию 12345)
     */
    explicit UDPSocketListener(int port = 12345) 
        : port_(port), sockfd_(-1), is_open_(false) {
        std::memset(&addr_, 0, sizeof(addr_));
        addr_.sin_family = AF_INET;
        addr_.sin_addr.s_addr = INADDR_ANY;
        addr_.sin_port = htons(port_);
    }

    /**
     * @brief Деструктор – автоматически закрывает сокет.
     */
    ~UDPSocketListener() {
        if (is_open_) {
            close();
        }
    }


    bool init() {
        if (is_open_) {
            return true; // уже открыт
        }

        sockfd_ = socket(AF_INET, SOCK_DGRAM, 0);
        if (sockfd_ < 0) {
            return false;
        }

        if (bind(sockfd_, (const struct sockaddr*)&addr_, sizeof(addr_)) < 0) {
            ::close(sockfd_);
            sockfd_ = -1;
            return false;
        }

        is_open_ = true;
        return true;
    }


    int receive(char* buffer, size_t buffer_size, struct sockaddr_in& client_addr) {
        if (!is_open_) {
            return -1;
        }

        socklen_t len = sizeof(client_addr);
        int n = recvfrom(sockfd_, buffer, buffer_size, 0, 
                         (struct sockaddr*)&client_addr, &len);
        if (n < 0) {
            return -1;
        }
        buffer[n] = '\0'; // завершаем строку
        return n;
    }


    void close() {
        if (is_open_ && sockfd_ >= 0) {
            ::close(sockfd_);
            sockfd_ = -1;
            is_open_ = false;
        }
    }


    bool isOpen() const {
        return is_open_;
    }

private:
    int port_;                ///< Порт для привязки
    int sockfd_;              ///< Дескриптор сокета
    struct sockaddr_in addr_; ///< Адрес привязки
    bool is_open_;            ///< Состояние сокета
};

#endif // SOCKETLISTENER_H