def writes(program: list[tuple], mode: str, size: int = 4096) -> list[str]:
    calls: list[str] = []

    def write(text: str) -> None:
        if text:
            calls.append(text)

    def run(steps: list[tuple], buffer: str) -> None:
        for i, (kind, *args) in enumerate(steps):
            if kind == "print":
                buffer += args[0]
                if mode == "full":
                    while len(buffer) >= size:
                        write(buffer[:size])
                        buffer = buffer[size:]
                else:
                    ready = buffer.rfind("\n") + 1 if mode == "line" else len(buffer)
                    write(buffer[:ready])
                    buffer = buffer[ready:]
            elif kind == "fork":
                run([*args[0], *steps[i + 1 :]], buffer)
            elif kind == "_exit":
                return
            else:
                write(buffer)
                buffer = ""
                if kind == "exit":
                    return
        write(buffer)

    run(program, "")
    return calls
