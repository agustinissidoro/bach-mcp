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

Composed by `bachmcp.renderer~` from a prompt. The prompts are in **Extras > bach-mcp >
3-buffer processing**.

**[▶ Dubstep and screams](docs/media/lukis.mp3?raw=true)**
> An experimental arrangement of Dubstep bass sounds, mixed with screaming voices. A
> dark atmospheric vibe, distorted and metallic sounds are mixed in too.

**[▶ Violin collage](docs/media/violin_collage.mp3?raw=true)**
> A sound collage like tape edit made of violin sounds. Each sample is different from
> the other […] differently processed so we understand them beloning to different
> places, perspectives, etc. […] The texture is dynamic and complex in density, space
> and rhythm. Changes are fast and abrupt.

**[▶ Ligetian texture](docs/media/ligetian_texture.mp3?raw=true)** (8 channels, here in stereo)
> A micropolyphonic texture in the style of Gyorgy Ligeti with non-instrument sounds.
> However, it's important that each sound has a strong tonal quality, so that the
> mass aggregation is able to render the characteristic shifting harmonic clustering
> […] We listen a continued mass of clustered sound with no attacks at all, just
> slightly shifting focus on different layers.

### Score

The model writes an algorithm that generates the score; its parameters become a panel
next to the `bach.roll`. From **Extras > bach-mcp > 2-symbolic processing >
03-generating a score**.

![A string quartet generated from the prompt below](docs/media/score-generator.png)

> write 8 bars in 4/4 for a string quartet. there's a same melody that's played at
> different speeds by all the strings, but using the same pitches and same octave. the
> melody is on a bohlen-pierce scale and it uses all tones, but make it cantabile and
> beautiful. […] on the 8th bar, all strings are back again to the beginning of the
> melody, and they land on the first note all together.
