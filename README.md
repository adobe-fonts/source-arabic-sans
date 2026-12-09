# Source Arabic Sans

[Source Arabic Sans](http://adobe-fonts.github.io/source-arabic-sans/)
is a set of OpenType fonts that have been designed to work well
in user interface (UI) environments.

## Getting involved

[Open an issue](https://github.com/adobe-fonts/source-arabic-sans/issues) or send a suggestion to Source Arabic Sans' designer [Paul D. Hunt](mailto:opensourcefonts@adobe.com?subject=[GitHub]%20Source%20Arabic%20Sans), for consideration.
[Contributing](CONTRIBUTING.md)

## Releases

* [Latest release](../../releases/latest)
* [All releases](../../releases)

## Building the fonts from source

### Requirements

To build the binary font files from source, you need to have installed the
[Adobe Font Development Kit for OpenType](https://github.com/adobe-type-tools/afdko/) (AFDKO).

### Building one font

The key to building the OTF fonts is `makeotf`, which is part of the AFDKO toolset.
Information and usage instructions can be found by executing `makeotf -h`. The TTFs
are generated with the `otf2ttf` and `ttfcomponentizer` tools.

Commands to build the Regular style OTF font:

```sh
$ cd Upright/Instances/Regular/
$ makeotf -f font.ufo -r -gs -omitMacNames
```

Commands to generate the Regular style TTF font:

```sh
$ otf2ttf SourceArabicSans-Regular.otf
$ ttfcomponentizer SourceArabicSans-Regular.ttf
```

### Building all non-variable fonts

For convenience, a shell script named **build.sh** is provided in the root directory.
It builds all OTFs and TTFs into `target/`, and can be executed by typing:

```sh
$ ./build.sh
```

or this on Windows:

```sh
> build.cmd
```

### Building the variable fonts

To build the variable TTF you must install **fontmake** using this command:

```sh
$ pip install fontmake
```

A Python script named **buildVFs.py** is provided in the root directory.
It generates both variable fonts (CFF2-OTF and TTF) into `target/VF/`, and can be executed by typing:

```sh
$ python3 buildVFs.py
```

### Building with `make`

To build all static OTF fonts using `make`:

```sh
$ make
```

To remove generated `.otf` and `.ttf` files inside `Upright/Instances/`:

```sh
$ make clean
```
