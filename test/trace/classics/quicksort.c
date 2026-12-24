#include <stdio.h>

static void swap(int *a, int *b)
{
    int t = *a;
    *a = *b;
    *b = t;
}

static void quicksort(int a[], int lo, int hi)
{
    if (lo >= hi) return;
    int pivot = a[hi], i = lo;
    for (int j = lo; j < hi; j++)
        if (a[j] < pivot)
            swap(&a[i++], &a[j]);
    swap(&a[i], &a[hi]);
    quicksort(a, lo, i - 1);
    quicksort(a, i + 1, hi);
}

int main(void)
{
    int nums[] = { 7, 2, 9, 4, 1, 8, 3, 6 };
    int n = sizeof nums / sizeof nums[0];
    quicksort(nums, 0, n - 1);
    for (int k = 0; k < n; k++)
        printf("%d ", nums[k]);
    puts("");
    return 0;
}
