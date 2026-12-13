int depth;

int down(int n) {
    depth = n;
    return down(n + 1) + 1;
}

int main(void) {
    return down(0);
}
