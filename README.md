# bach-mcp

A Max package that connects `bach.roll` and `buffer~` to a language model. You
describe what you want in words: the model writes algorithms that run inside Max,
with parameter panels you can play, or composes sound from your own sound databases
and Freesound. It works with Claude or with a model running on your computer.

## Installation

You need **macOS**, **Max 9** and the **bach** package (from Max's Package Manager).

**With the installer** (Apple Silicon):

1. Download `bachmcp-Installer-<version>.dmg` from the
   [latest release](https://github.com/agustinissidoro/bach-mcp/releases/latest) and
   open **bachmcp Installer** right from the disk image.
2. The app is not signed: the first time, open **System Settings > Privacy &
   Security**, click **Open Anyway**, and confirm.
3. Keep **Recommended** and click **Install**.

**From git** (Python 3.11 or newer):

```bash
git clone https://github.com/agustinissidoro/bach-mcp.git ~/Documents/Max\ 9/Packages/bach-mcp
```

Restart Max and follow **Extras > bach-mcp > 1-installation and basic usage**.

## Examples

### Sound

Composed by `bachmcp.renderer~` from these prompts.

**Dubstep and screams**

[▶ Listen](docs/media/lukis.mp4)

> An experimental arrangement of Dubstep bass sounds, mixed with screaming voices. A
> dark atmospheric vibe, distorted and metallic sounds are mixed in too.

**Violin collage**

[▶ Listen](docs/media/violin_collage.mp4)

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

[▶ Listen](docs/media/ligetian_texture.mp4)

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
