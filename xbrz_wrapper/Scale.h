// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "xbrz.h"

#if defined(_WIN32)
#  if defined(BUILDING_DLL)
#    define DLL_API __declspec(dllexport)
#  else
#    define DLL_API __declspec(dllimport)
#  endif
#else
#  define DLL_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

	DLL_API void Scale(size_t factor, const uint32_t* src, uint32_t* trg,
		int srcWidth, int srcHeight, int colFmt, int yFirst, int yLast);

#ifdef __cplusplus
}
#endif