The tests call these functions. What is inside a `struct slab_cache` is up to you: they only hold a pointer to one.

```c
struct slab_cache;
struct slab_counts { size_t empty, partial, full; };

/* A cache for objects of one size and alignment, without a slab yet.
   NULL when there is no memory, or a slab has no room for an object. */
struct slab_cache *cache_new(size_t size, size_t align, size_t slab_size);

/* How many objects one slab holds. */
size_t cache_per_slab(const struct slab_cache *c);

/* Room for one object. NULL when there is no memory for a new slab. */
void *cache_alloc(struct slab_cache *c);
void cache_free(struct slab_cache *c, void *object);

/* How many slabs hold nothing, some objects, or as many as they can. */
struct slab_counts cache_count(const struct slab_cache *c);

/* Gives all empty slabs back and says how many there were. */
size_t cache_shrink(struct slab_cache *c);

/* Gives everything back, also slabs with objects in them. */
void cache_delete(struct slab_cache *c);
```

- `align` and `slab_size` are powers of two, such as 8 and 4096.
- Take every slab from `malloc` or `aligned_alloc` in one piece of `slab_size` bytes, and only when no slab has a free slot. An empty slab stays until `cache_shrink`.
- What you note down about a slab may lie in the slab itself, and take up to 256 bytes of it, or lie somewhere else.
- `cache_free` only gets objects that this cache handed out and that are still in use.

How the padding of two layouts changes the number of slots is for you to print and explain.
