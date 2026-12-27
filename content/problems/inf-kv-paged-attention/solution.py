import heapq


def paged_attention_allocate(block_size: int, total_blocks: int, events: list[tuple]) -> dict:
    """Handles ("append", name), ("fork", (name, new_name)) and ("free", name). Returns tables, free blocks, failure."""
    free = list(range(total_blocks))
    owners = [0] * total_blocks
    tables, lengths = {}, {}

    def release(block):
        owners[block] -= 1
        if owners[block] == 0:
            heapq.heappush(free, block)

    failed_at = None
    for i, (event, name) in enumerate(events):
        if event == "append":
            table, length = tables.get(name, []), lengths.get(name, 0)
            full = length % block_size == 0
            shared = not full and owners[table[-1]] > 1
            if full or shared:
                if not free:
                    failed_at = i
                    break
                if shared:
                    release(table.pop())
                block = heapq.heappop(free)
                owners[block] = 1
                table.append(block)
            tables[name], lengths[name] = table, length + 1
        elif event == "fork":
            source, copy = name
            tables[copy], lengths[copy] = tables[source].copy(), lengths[source]
            for block in tables[copy]:
                owners[block] += 1
        elif name in tables:
            for block in tables.pop(name):
                release(block)
            del lengths[name]
    return {"block_tables": tables, "free_blocks_remaining": len(free), "out_of_memory_at_event": failed_at}
