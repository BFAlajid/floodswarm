// let the water out: cut a one-square path through every false dam in the 30 m surface (up to 12 m high), fill what is left of the pits
#include <cstdio>
#include <vector>
#include <queue>
#include <cmath>
#include <algorithm>
using namespace std;
int main() {
    int W, H; FILE *f = fopen("size.txt", "r"); if (fscanf(f, "%d %d", &W, &H) != 2) return 1; fclose(f); int N = W * H;
    vector<float> g(N); vector<unsigned char> sea(N), ch(N); f = fopen("g0.raw", "rb"); if (fread(g.data(), 4, N, f) != (size_t)N) return 1; fclose(f); f = fopen("sea.raw", "rb"); if (fread(sea.data(), 1, N, f) != (size_t)N) return 1; fclose(f); f = fopen("chan.raw", "rb"); if (fread(ch.data(), 1, N, f) != (size_t)N) return 1; fclose(f);
    vector<float> z = g, g1 = g; vector<int> to(N, -1), order; vector<char> in(N, 0); typedef pair<float, int> P; priority_queue<P, vector<P>, greater<P>> q; order.reserve(N);
    for (int i = 0; i < N; i++) { int x = i % W, y = i / W; if (sea[i] || !x || !y || x == W - 1 || y == H - 1) { q.push({z[i], i}); in[i] = 1; } }
    int dx[] = {1, 1, 0, -1, -1, -1, 0, 1}, dy[] = {0, 1, 1, 1, 0, -1, -1, -1};
    while (!q.empty()) { P p = q.top(); q.pop(); int i = p.second, x = i % W, y = i / W; order.push_back(i);
        for (int k = 0; k < 8; k += 1) { int X = x + dx[k], Y = y + dy[k], j = Y * W + X; if (X < 0 || Y < 0 || X >= W || Y >= H || in[j]) continue; if (dx[k] && dy[k]) continue; in[j] = 1; to[j] = i; z[j] = max(z[j], z[i]); q.push({z[j], j}); } }      /* four neighbours only: the flow model has no diagonal flow */
    // fill pits deeper than 12 m down to 12 m, then cut
    long pits = 0, cutn = 0; double worst = 0; for (int i = 0; i < N; i++) { if (z[i] - g1[i] > .05f) pits++; if (z[i] - g1[i] > 12) g1[i] = z[i] - 12; }
    for (int n = N - 1; n >= 0; n--) { int i = order[n], j = to[i]; if (j < 0 || sea[i]) continue; if (sea[j]) continue; if (g1[j] > g1[i] - .002f) { float nz = g1[i] - .002f; if (nz < -2.5f) nz = -2.5f; if (g[j] - nz > .1f) cutn++; worst = max(worst, (double)(g[j] - nz)); g1[j] = min(g1[j], nz); } }
    printf("squares in pits %ld, squares cut %ld, deepest cut %.1f m\n", pits, cutn, worst);
    f = fopen("g.raw", "wb"); fwrite(g1.data(), 4, N, f); fclose(f);
}
