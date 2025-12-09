# Compiles programs for the 1bpc architecture.

from compiler.compiler import compile_source, get_output, print_notes
from compiler.memory_map import NoteType
from compiler.export import export_memory_map
import time


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description=("Compile 1bpc assembly source code into binary memory "
                     "map.\n"
                     "Examples:\n"
                     "  python main.py source.txt output.txt\n"
                     "  python main.py --show-labels --note-level info "
                     "--word-wrap-limit 80 --add-address-numbers"
                     "--add-token-notes source.txt "
                     "output.txt")
    )
    parser.add_argument("source_file", help="Path to the source code file.")
    parser.add_argument("output_file", nargs='?',
                        help="Path to the output file (optional).")
    parser.add_argument(
        "--show-labels",
        action="store_true",
        help="Show labels in the output."
    )
    parser.add_argument(
        "--note-level",
        choices=["error", "warning", "comment", "info"],
        help="Minimum note level to display."
    )
    parser.add_argument(
        "--spread-notes",
        action="store_true",
        help="Allow notes to be spread over multiple lines."
    )
    parser.add_argument(
        "--word-wrap-limit",
        type=int,
        help="Set word wrap limit for notes."
    )
    parser.add_argument(
        "--add-address-numbers",
        action="store_true",
        help="Add address numbers to the output."
    )
    parser.add_argument(
        "--show-token-src",
        action="store_true",
        help="Show the source text of each token in the output."
    )
    parser.add_argument(
        "--add-token-notes",
        action="store_true",
        help="Add token notes to the output."
    )
    parser.add_argument(
        "--use-hashtags",
        action="store_true",
        help="Use '#' for 1s and '-' for 0s in the binary output."
    )
    parser.add_argument(
        "--auto-recompile",
        action="store_true",
        help="Automatically recompile on source file changes."
    )
    parser.add_argument(
        "--export-mtech",
        action="store_true",
        help="Export the compiled memory map to the MTech workshop data.json "
        "file."
    )
    args = parser.parse_args()

    note_level: NoteType | None = None
    note_level_map = {
        "error": NoteType.ERROR,
        "warning": NoteType.WARNING,
        "comment": NoteType.COMMENT,
        "info": NoteType.INFO
    }
    if args.note_level:
        if args.note_level in note_level_map:
            note_level = note_level_map[args.note_level]
        else:
            print(f"Invalid note level: {args.note_level}")
            exit(1)

    if args.word_wrap_limit is not None and args.word_wrap_limit < 40:
        print("Word wrap limit must be at least 40.")
        exit(1)

    if args.word_wrap_limit is not None:
        args.spread_notes = True

    def compile_and_output():
        start_time = time.time()

        print(f"Reading {args.source_file}...")

        with open(args.source_file, 'r') as f:
            source_code = f.read()

        print("Compiling source code...")

        memory_map = compile_source(source_code)

        print("Generating output...")

        output = get_output(
            memory_map,
            show_labels=args.show_labels,
            note_level=note_level,
            spread_notes=args.spread_notes,
            word_wrap_limit=args.word_wrap_limit,
            add_address_numbers=args.add_address_numbers,
            show_token_src=args.show_token_src,
            add_token_notes=args.add_token_notes,
            use_hashtags=args.use_hashtags
        )

        if args.output_file:
            output_file = args.output_file
        else:
            output_file = "compiled.txt"

        print(f"Writing output to {output_file}...")

        with open(output_file, 'w') as f:
            f.write(output)

        if args.export_mtech:
            print("Exporting memory map to MTech data.json...")
            export_memory_map(memory_map)

        print("Done.")

        print("")

        print_notes(memory_map, note_level, args.word_wrap_limit)
        print(f"Finished in {time.time() - start_time:.4f} seconds.")

    compile_and_output()

    if not args.auto_recompile:
        exit(0)

    import os

    last_mtime = os.path.getmtime(args.source_file)
    print("Watching for changes...")
    try:
        while True:
            time.sleep(.1)
            current_mtime = os.path.getmtime(args.source_file)
            if current_mtime != last_mtime:
                print("\nSource file changed, recompiling...\n")
                compile_and_output()
                last_mtime = current_mtime
                print("Watching for changes...")
    except KeyboardInterrupt:
        print("\nExiting.")
