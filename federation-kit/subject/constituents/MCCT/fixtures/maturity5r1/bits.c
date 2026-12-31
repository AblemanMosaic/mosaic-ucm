unsigned long long kernel(unsigned long long x, unsigned long long y) { return ((x & y) | (x ^ y)) ^ ~x; }
