package org.zhixiaoce.aperture;

/** A serial pass over the configured lines of one live channel. */
final class CinemaLineAttempts {
    private final int count;
    private int current;
    private int tried = 1;

    CinemaLineAttempts(int count, int selected) {
        if (count < 1 || selected < 0 || selected >= count) throw new IllegalArgumentException("Invalid line selection");
        this.count = count;
        current = selected;
    }

    int next() {
        if (tried >= count) return -1;
        tried++;
        current = (current + 1) % count;
        return current;
    }
}
