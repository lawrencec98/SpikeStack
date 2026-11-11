#include "EncodingAlgorithms.hpp"

#include <cmath>


void RateCoder::Encode(uint8_t* buffer, int height, int width, Event* output)
{
    int buffersize = height * width;

    Event out;

    for (int i = 0; i < buffersize; i++)
    {
        uint8_t diff = m_prevBuffer[i] - buffer[i];
        
        if (diff == 0) continue; // no event here.
        
        out.timestamp = std::chrono::steady_clock::now();
        out.x = i % width;
        out.y = i / width;
        
        if (diff > 0) // this means brightness decreased from last frame
        {
            // Need to check if log diff exceeds threshold
            double logprev = std::log(m_prevBuffer[i]);
            double logcurr = std::log(buffer[i]);

            if (logprev - logcurr > m_contrastThreshold)
            {
                out.polarity = false; 
            }
        }
        else 
        {
            // Need to check if log diff exceeds threshold
            double logprev = std::log(m_prevBuffer[i]);
            double logcurr = std::log(buffer[i]);

            if (logprev - logcurr > m_contrastThreshold)
            {
                out.polarity = false; 
            }
        }
    }
}
