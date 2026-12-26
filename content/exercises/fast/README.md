# Fast by the shape of the work

**Environment** — Linux · C17 on x86-64 with AVX2, and Python 3 with NumPy

Two kernels, the small programs in which a model spends its time. The first multiplies matrices on a core of your own machine, and you measure what you win. The second computes attention on a GPU that is a page of Python: it takes no seconds, but it counts every byte that is moved, and it refuses a program that keeps too much.

Both do the same arithmetic as the slow versions. What changes is the order of the work, so that numbers are used many times while they are close.

**Before you start** — For the first you should have written loops over arrays in C, and know what a cache line is. For the second you should know what attention computes, and have merged the softmax of two pieces of a row.

1. [Keep a core busy](gemm.md)
1. [Attention without the matrix](flash.md)

**Read and investigate** — A tile of the first kernel is 6 by 16, and one of the second is 64 by 64. What decides the size in each case?
