# Shared CLI/TUI workflow
build:
    cargo build

release:
    cargo build --release

test:
    cargo test --workspace
    python3 -m unittest discover -s tests -v

run *ARGS:
    cargo run -p sislabforge-tui -- {{ARGS}}

generate input format="both" out="./out":
    cargo run -p sislabforge-tui -- --input '{{input}}' --format '{{format}}' --out '{{out}}'

capture-code input out="code.png":
    cargo run -p sislabforge-tui -- --capture-code '{{input}}' --capture-out '{{out}}'

doctor:
    python3 scripts/labforge.py doctor

# Refresh tools/assets/skills while preserving existing user laboratories.
package destination="../LabForge":
    python3 scripts/package_labkit.py '{{destination}}'

# Documentation source is docs/; generated HTML stays under build/.
docs:
    mdbook build
