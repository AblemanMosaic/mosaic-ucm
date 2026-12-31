unsigned long long helper(unsigned long long x) { return x + 7ULL; }
unsigned long long kernel(unsigned long long x, unsigned long long y) { unsigned long long t = x > y; return helper(x != y) + t; }
