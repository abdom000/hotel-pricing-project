#!/bin/sh
# What the container does at every start (docs/11, "Commands"). When one command fails, the next one
# does not run, so the website never works with half of its data.
set -e

case "$SAMPLE_DATA" in
    "" | small | large) ;;
    *)
        echo "SAMPLE_DATA must be small, large or empty. It is \"$SAMPLE_DATA\"." >&2
        exit 1
        ;;
esac

python -m hotel_pricing migrate
python -m hotel_pricing setup
if [ -n "$SAMPLE_DATA" ]; then
    python -m hotel_pricing sample "$SAMPLE_DATA"
fi

# With "exec" the server takes the place of this script. Otherwise it would not hear that the
# container has to stop.
exec python -m hotel_pricing serve --host 0.0.0.0 --port 8000
