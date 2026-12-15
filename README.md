# bach-mcp

A Max package for computer-assisted composition (CAC) with an AI infrastructure at
its core. Language models, connected through the Model Context Protocol (MCP), turn
prompts into code; machine-listening models analyse sound, so that material can be
found and shaped by how it sounds.

Everything is built around algorithms. They manipulate musical material in three
domains: symbolic scores (`bach.roll`), tape (`buffer~`) and real-time DSP. Each
algorithm stays in Max, readable and editable, with a parameter panel to play it.
It works with Claude or with a model running on your computer.

## Installation

You need **macOS**, **Max 9** and the **bach** package (from Max's Package Manager).

### Recommended: clone the repository

Needs Python 3.11 or newer. Updating is then a `git pull`.

```bash
git clone https://github.com/agustinissidoro/bach-mcp.git ~/Documents/Max\ 9/Packages/bach-mcp
```

Restart Max and follow **Extras > bach-mcp > 1-installation and basic usage**.

### Easy: the installer

Apple Silicon only. Nothing else to install: it brings its own Python.

1. Download `bachmcp-Installer-<version>.dmg` from the
   [latest release](https://github.com/agustinissidoro/bach-mcp/releases/latest) and
   open **bachmcp Installer** right from the disk image.
2. The app is not signed: the first time, open **System Settings > Privacy &
   Security**, click **Open Anyway**, and confirm.
3. Keep **Recommended** and click **Install**.

## Examples

### Sound

Composed by `bachmcp.renderer~` from these prompts.

**Dubstep and screams**

https://github.com/user-attachments/assets/f648cecd-fe2b-4f76-8ab9-7d0c7722dbe0

> An experimental arrangement of Dubstep bass sounds, mixed with screaming voices. A
> dark atmospheric vibe, distorted and metallic sounds are mixed in too.

**Violin collage**

https://github.com/user-attachments/assets/c648361a-911d-48be-a5c1-96756cf60e36

> A sound collage like tape edit made of violin sounds. Each sample is different from
> the other, so we listen different versions of violins playing very different things -
> each sample is also differently processed so we understand them beloning to
> different places, perspectives, etc. It's important that we listen different spaces.
> Samples are meaningful gestures, attacks, one-shot techniques. Avoid samples too
> short that we can't relate to something musical - but also avoid samples that are
> too long.
>
> The texture is dynamic and complex in density, space and rhythm. Changes are fast
> and abrupt. A collage means that a following event is really different and unrelated
> to the previous event.
>
> I want to control density over time with a function; I also want to control a spread
> of space and processing.

**Ligetian texture** (8 channels, here in stereo)

https://github.com/user-attachments/assets/834ab82e-410b-418f-a6c1-fd0c3f41c738

> A micropolyphonic texture in the style of Gyorgy Ligeti with non-instrument sounds.
> However, it's important that each sound has a strong tonal quality, so that the mass
> aggregation is able to render the characteristic shifting harmonic clustering, which
> is its most relevant feature. The texture is very dense and it's soft and even in
> loudness. Its sonic qualities evolve and change gradually as they move through
> space. We listen a continued mass of clustered sound with no attacks at all, just
> slightly shifting focus on different layers. Some times we can hear internal
> beatings due to the proximity of layers and their different speeds. The movement is
> very organic.

### Score

The model writes an algorithm that generates the score in a `bach.roll`.

![A string quartet generated from the prompt below](docs/media/score-generator.png)

> write 8 bars in 4/4 for a string quartet. there's a same melody that's played at
> different speeds by all the strings, but using the same pitches and same octave. the
> melody is on a bohlen-pierce scale and it uses all tones, but make it cantabile and
> beautiful. make the melody and sparse the rythm in such a way that on the 8th bar,
> all strings are back again to the beginning of the melody, and they land on the
> first note all together. the 8th bar only plays this first note sustained. pitch C
> is forbidden as 1st note.
