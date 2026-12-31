unsigned long long kernel(unsigned long long x, unsigned long long y) { return y < 64ULL ? x << y : 0ULL; }
