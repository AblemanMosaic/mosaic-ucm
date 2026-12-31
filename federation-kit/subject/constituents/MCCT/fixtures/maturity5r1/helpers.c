unsigned long long mix(unsigned long long a, unsigned long long b) { unsigned long long t = a + b; return t ^ (a >> (b & 63ULL)); }
unsigned long long kernel(unsigned long long x, unsigned long long y) { unsigned long long z = mix(x, y); return z < x ? mix(z, x) : z; }
