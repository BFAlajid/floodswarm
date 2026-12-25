// fill the pits, find where every square drains, and which squares drain into the study boxes
#include <cstdio>
#include <vector>
#include <queue>
#include <cmath>
#include <cstdlib>
#include <algorithm>
using namespace std;
int main(int c, char **v) {
    int W, H; FILE *f = fopen("size.txt", "r"); if (fscanf(f, "%d %d", &W, &H) != 2) return 1; fclose(f); int N = W * H;
    vector<float> g(N), z; vector<unsigned char> sea(N), ch(N); f = fopen("g.raw", "rb"); if (fread(g.data(), 4, N, f) != (size_t)N) return 1; fclose(f); f = fopen("sea.raw", "rb"); if (fread(sea.data(), 1, N, f) != (size_t)N) return 1; fclose(f); f = fopen("chan.raw", "rb"); if (fread(ch.data(), 1, N, f) != (size_t)N) return 1; fclose(f);
    z = g; vector<int> to(N, -1), order; vector<char> in(N, 0); typedef pair<float, int> P; priority_queue<P, vector<P>, greater<P>> q;
    for (int i = 0; i < N; i++) { int x = i % W, y = i / W; if (sea[i] || !x || !y || x == W - 1 || y == H - 1) { q.push({z[i], i}); in[i] = 1; } }
    int dx[] = {1, 1, 0, -1, -1, -1, 0, 1}, dy[] = {0, 1, 1, 1, 0, -1, -1, -1};
    while (!q.empty()) { P p = q.top(); q.pop(); int i = p.second, x = i % W, y = i / W; order.push_back(i);
        for (int k = 0; k < 8; k++) { int X = x + dx[k], Y = y + dy[k], j = Y * W + X; if (X < 0 || Y < 0 || X >= W || Y >= H || in[j]) continue; in[j] = 1; to[j] = i; z[j] = max(z[j], z[i] + 1e-4f); q.push({z[j], j}); } }
    vector<float> acc(N, 1); for (int n = N - 1; n >= 0; n--) { int i = order[n]; if (sea[i]) continue; if (to[i] >= 0) acc[to[i]] += acc[i]; }
    // study boxes, in cells
    double X0 = 560010, Y1 = 1180020; double box[2][4] = {{581000, 1125500, 593000, 1139500}, {601000, 1145000, 613000, 1159000}};
    vector<unsigned char> up(N, 0);
    for (int b = 0; b < 2; b++) { vector<char> m(N, 0); for (int n = 0; n < N; n++) { int i = order[n]; double x = X0 + (i % W + .5) * 30, y = Y1 - (i / W + .5) * 30; if (sea[i]) continue; if ((x > box[b][0] && x < box[b][2] && y > box[b][1] && y < box[b][3]) || (to[i] >= 0 && m[to[i]])) { m[i] = 1; up[i] |= 1 << b; } }
        int a0 = W, a1 = 0, b0 = H, b1 = 0; long k = 0; for (int i = 0; i < N; i++) if (m[i]) { k++; a0 = min(a0, i % W); a1 = max(a1, i % W); b0 = min(b0, i / W); b1 = max(b1, i / W); }
        printf("box %d: land that drains in %.1f km2, x %.0f..%.0f y %.0f..%.0f, %d x %d cells\n", b, k * .0009, X0 + a0 * 30, X0 + (a1 + 1) * 30, Y1 - (b1 + 1) * 30, Y1 - b0 * 30, a1 - a0 + 1, b1 - b0 + 1); }
    f = fopen("acc.raw", "wb"); fwrite(acc.data(), 4, N, f); fclose(f); f = fopen("up.raw", "wb"); fwrite(up.data(), 1, N, f); fclose(f); f = fopen("fill.raw", "wb"); fwrite(z.data(), 4, N, f); fclose(f);
    // biggest rivers where they meet the sea
    vector<P> m; for (int i = 0; i < N; i++) if (!sea[i] && to[i] >= 0 && sea[to[i]]) m.push_back({acc[i], i}); sort(m.rbegin(), m.rend());
    for (int k = 0; k < 14; k++) { int i = m[k].second; printf("mouth %.1f km2 at %.0f %.0f\n", m[k].first * .0009, X0 + (i % W + .5) * 30, Y1 - (i / W + .5) * 30); }
}
