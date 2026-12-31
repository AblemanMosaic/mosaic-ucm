unsigned long long kernel(unsigned long long x, unsigned long long y) { return (x <= y) == (y >= x) ? (x != y) : (x > y); }
