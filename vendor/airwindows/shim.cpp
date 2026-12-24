// Verbity2 を Python から呼ぶための入口。kanadeus で書いた物
#include "audioeffectx.h"
#include "Verbity2.h"
extern "C" void verbity2(double *l, double *r, int n, float size, float sustain, float mulch) {
    srand(1);
    Verbity2 *v = new Verbity2(nullptr);
    v->setParameter(0, size); v->setParameter(1, sustain); v->setParameter(2, mulch); v->setParameter(3, 1.0f);
    double *io[2] = {l, r};
    v->processDoubleReplacing(io, io, n);
    delete v;
}
