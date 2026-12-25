# Cat Bakery Image — a cat secretly running a Christmas bakery

![competition](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)
![rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/mietrea519-cyber/cat-bakery-image/rank.svg)
![reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/mietrea519-cyber/cat-bakery-image/reward.svg)

Entry for [A Cat Secretly Running a Christmas Bakery: Picture Contest](https://make.fun/c/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf) on make.fun.

## The picture

Two in the morning, the sign says CLOSED, snow is falling outside — and
the bakery is very much open. An orange tabby in a flour-dusted apron and
a slightly askew chef hat has been caught mid-shift: one paw pressed to
its lips ("SHHH!"), the other holding out a tray of fresh gingerbread
men to its secret customers, a queue of scarf-wearing mice, one of them
holding up a single gold coin. The chalk menu gives the game away —
tonight: warm milk, mouse pie, shhh... Around them: a brick oven with
the fire going and loaves inside, shelves of jam jars and bread, a
gingerbread house, string lights and garlands, a wreath, a little
Christmas tree, a slumped flour sack, and a trail of floury paw prints
sneaking across the floor.

## How it is made

`main.py` is pure Python standard library — no Pillow, no network. A
small scanline rasterizer (rectangles, ellipses, polygons, thick lines,
a 5x7 bitmap font for the signs) draws the storybook scene at double
size, box-downsamples it to 1024x1024 for soft edges, and encodes the
PNG by hand with `zlib` and `struct`.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, well under 1 MiB).
