unsigned long long helper(unsigned long long x, unsigned long long y) { return x << y; }
unsigned long long kernel(unsigned long long x, unsigned long long y) { unsigned long long a = x == 0ULL ? 3ULL : helper(x,y); return a ^ 5ULL; }
