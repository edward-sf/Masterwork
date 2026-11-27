"""Print the status of the tracked items."""
import argparse


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tally", description="Tally tracked items")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    items = {"open": 3, "done": 5}
    for name, count in items.items():
        print("%s: %d" % (name, count))
    if args.verbose:
        print("total: %d" % sum(items.values()))


if __name__ == "__main__":
    main()
