// C++17 CPU trainer. Truncated BPTT through an input-gated diagonal recurrence.
// Four sampled noise words per positive next word (noise follows corpus
// frequency).
#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
using namespace std;
constexpr int D = WIDTH, L = 8, V = 8192;
struct Token {
  int row, word;
};
struct Vec {
  float x[D];
};
struct Layer {
  Vec offset, gate;
};
int main(int argc, char **argv) {
  if (argc != 3)
    return 2;
  long budget = stol(argv[1]);
  string path = argv[2];
  ifstream f("stream", ios::binary | ios::ate);
  if (!f)
    return 3;
  vector<Token> text(f.tellg() / sizeof(Token));
  f.seekg(0);
  f.read((char *)text.data(), text.size() * sizeof(Token));
  int rows = 0;
  for (auto t : text)
    rows = max(rows, t.row + 1);
  vector<Layer> table(rows);
  vector<Vec> head(V);
  mt19937 rng(801+D);
  normal_distribution<float> init(0, .08f);
  for (auto &r : table)
    for (int k = 0; k < D; k++) {
      r.offset.x[k] = init(rng);
      r.gate.x[k] = .65f + init(rng);
    }
  for (auto &w : head)
    for (float &x : w.x)
      x = init(rng);
  auto original = table;
  long step = 0;
  double elapsed = 0;
  auto io = [&](auto &fin, auto fn) {
    fn(fin, (char *)&step, sizeof(step));
    fn(fin, (char *)&elapsed, sizeof(elapsed));
    fn(fin, (char *)table.data(), rows * sizeof(Layer));
    fn(fin, (char *)head.data(), V * sizeof(Vec));
  };
  ifstream ck(path, ios::binary);
  if (ck) {
    io(ck, [](auto &s, char *b, size_t n) { s.read(b, n); });
    ck >> rng;
    if (!ck)
      return 4;
  }
  auto start = chrono::steady_clock::now();
  long n = text.size() - 80000;
  double loss = 0;
  for (; step < budget;) {
    int i = rng() % (n - L);
    float lr = .025f * (1 - .92f * step / budget);
    Vec state[L + 1] = {}, delta[L + 1] = {};
    for (int j = 0; j < L; j++) {
      auto &r = table[text[i + j].row];
      auto &h = state[j + 1];
      for (int k = 0; k < D; k++)
        h.x[k] = state[j].x[k] * r.gate.x[k] + r.offset.x[k];
      int target = text[i + j + 1].word;
      for (int b = 0; b < 5; b++) {
        int id = b ? rng() % n : i + j + 1;
        auto &w = head[text[id].word];
        float z = 0;
        for (int k = 0; k < D; k++)
          z += w.x[k] * h.x[k];
        float p = 1 / (1 + expf(-z));
        if (!b)
          loss -= logf(max(p, 1e-8f));
        float e = (!b) - p;
        for (int k = 0; k < D; k++) {
          delta[j + 1].x[k] += e * w.x[k];
          w.x[k] = clamp(w.x[k] + lr * e * h.x[k], -2.f, 2.f);
        }
      }
    }
    for (int j = L - 1; j >= 0; j--) {
      auto &r = table[text[i + j].row];
      for (int k = 0; k < D; k++) {
        float a = clamp(delta[j + 1].x[k], -2.f, 2.f);
        delta[j].x[k] += a * r.gate.x[k];
        r.offset.x[k] = clamp(r.offset.x[k] + lr * a, -2.f, 2.f);
        r.gate.x[k] = clamp(r.gate.x[k] + lr * a * state[j].x[k], 0.f, 1.12f);
      }
    }
    step += L;
    if (step % 10000000 == 0 || step == budget) {
      elapsed +=
          chrono::duration<double>(chrono::steady_clock::now() - start).count();
      ofstream out(path + ".tmp", ios::binary);
      io(out, [](auto &s, char *b, size_t n) { s.write(b, n); });
      out << rng;
      out.close();
      if (!out || rename((path + ".tmp").c_str(), path.c_str()))
        return 5;
      long changed = 0;
      for (int a = 0; a < rows; a++)
        for (int k = 0; k < D; k++) {
          changed += table[a].offset.x[k] != original[a].offset.x[k];
          changed += table[a].gate.x[k] != original[a].gate.x[k];
        }
      cout << step << " seconds " << elapsed << " tokens/s " << step / elapsed
           << " positive NLL " << loss / (budget<10000000?budget:10000000) << " changed " << changed
           << "/" << rows * 2 * D << endl;
      loss = 0;
      start = chrono::steady_clock::now();
    }
  }
  ofstream audit(path + ".mask", ios::binary);
  for (int a = 0; a < rows; a++) {
    for (int k = 0; k < D; k++)
      audit.put(table[a].offset.x[k] != original[a].offset.x[k]);
    for (int k = 0; k < D; k++)
      audit.put(table[a].gate.x[k] != original[a].gate.x[k]);
  }
}
