#ifndef ENCODING_ALGORITHMS_HPP
#define ENCODING_ALGORITHMS_HPP


#include <cstdint>
#include <chrono>

/*
    This header/module contains algorithms that encode regular RGB images and videos into spike trains.
*/


struct Event {
    uint16_t x;
    uint16_t y;
    std::chrono::time_point<std::chrono::steady_clock> timestamp;
    bool polarity; 
};


class RateCoder
{
public:
    void Start();
    void Stop();
private:
    void Encode(uint8_t* buffer, int height, int width, Event* output);
    uint8_t* m_prevBuffer;
    int m_prevHeight;
    int m_prevWidth;

    float m_contrastThreshold = 0.15;
};



void TemporalCoding(uint8_t buffer, int height, int width)
{

}



#endif //ENCODING_ALGORITHMS_HPP