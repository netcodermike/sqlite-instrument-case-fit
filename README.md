# SQLite Instrument Case Fit

Match synthetic instrument dimensions to suitable cases and rank the clearances using a SQLite join.

![Output from the bundled sample run](docs/demo.webp)

## Run

Use Python 3.11 or newer with its bundled SQLite.

```sh
python app.py sample.json
```

Enter bounding dimensions in whole millimeters and the desired padding on each side. Set canQuarterTurn when length and width can be swapped. The SQLite query checks the padded bounding boxes, chooses one orientation per fit, and lists the smaller case interiors first. Clearance is what remains on each axis after the full padding allowance.

Run `python check.py` with Python 3.11 or newer to verify the sample and validation behavior.
