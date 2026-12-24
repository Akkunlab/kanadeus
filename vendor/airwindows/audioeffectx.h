// VST SDK なしで Verbity2 を組み立てるための、最小の代わり。kanadeus で書いた物で、VST SDK も Airwindows のコードも含まない
#pragma once
#define __audioeffect__
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
typedef int32_t VstInt32;
typedef void *audioMasterCallback;
enum { kVstMaxProgNameLen = 24, kVstMaxParamStrLen = 8, kVstMaxProductStrLen = 64, kVstMaxVendorStrLen = 64 };
enum VstPlugCategory { kPlugCategEffect = 1 };
inline void vst_strncpy(char *d, const char *s, size_t n) { strncpy(d, s, n); d[n] = 0; }
struct AudioEffect { virtual ~AudioEffect() {} };
struct AudioEffectX : AudioEffect {
    AudioEffectX(audioMasterCallback, int, int) {}
    double getSampleRate() { return 48000.0; }
    void setNumInputs(int) {}
    void setNumOutputs(int) {}
    void setUniqueID(unsigned long) {}
    void canProcessReplacing() {}
    void canDoubleReplacing() {}
    void programsAreChunks(bool) {}
    void float2string(float v, char *t, int n) { snprintf(t, n, "%f", v); }
};
