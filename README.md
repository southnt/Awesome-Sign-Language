# Awesome Sign Language [![Awesome](https://awesome.re/badge.svg)](https://awesome.re)

Papers, datasets, tools and events for sign language research, kept as checked, reusable data.

**[Open the website](https://southnt.github.io/Awesome-Sign-Language/)** · [Suggest an entry](https://github.com/southnt/Awesome-Sign-Language/issues/new/choose) · [How to contribute](CONTRIBUTING.md)

## What this is

Work on sign language is spread over computer vision, language processing, speech, accessibility and linguistics. This project keeps it in one place that you can search, filter and reuse.

On the website you can:

- filter papers by category, venue, year, sign language and tag
- see upcoming deadlines for workshops and conferences, and subscribe to them in your calendar
- compare datasets by size, vocabulary, signers and licence
- download everything as JSON, or follow new papers in a feed reader

## Browse on GitHub

- **Recognition:** [isolated signs](lists/papers-isolated-recognition.md), [continuous signing](lists/papers-continuous-recognition.md), [general and fingerspelling](lists/papers-recognition-other.md)
- **Translation and production:** [translation](lists/papers-translation.md), [production](lists/papers-production.md)
- **Methods and data:** [pre-training and unified models](lists/papers-representation-learning.md), [retrieval, spotting and segmentation](lists/papers-retrieval-segmentation.md), [dataset and benchmark papers](lists/papers-dataset-benchmark.md)
- **Language and community:** [linguistics, notation and cognition](lists/papers-linguistics.md), [Deaf community, ethics and accessibility](lists/papers-community-ethics.md)
- **Overviews:** [surveys](lists/papers-survey.md)
- **Beyond papers:** [datasets](lists/datasets.md), [events](lists/events.md), [tools and community](lists/tools.md)

## How it works

Every entry is one small YAML file in [`data/`](data). The lists and the website are built from those files, so nothing has to be updated twice. Entries marked ✓ were compared with their official page; the others still need [a check](CONTRIBUTING.md#check-an-imported-entry).

## Contribute

You can suggest a paper, dataset or event, or report a mistake, with [a form](https://github.com/southnt/Awesome-Sign-Language/issues/new/choose). If you prefer Git, add one file and open a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) explains both.

## Credits

The first version of the data drew on these lists. Thank you to their maintainers.

- [VIPL-SLP/Awesome-Sign-Language-Processing](https://github.com/VIPL-SLP/Awesome-Sign-Language-Processing)
- [ZechengLi19/Awesome-Sign-Language](https://github.com/ZechengLi19/Awesome-Sign-Language)
- [yclinhh/Awesome-Sign-Language](https://github.com/yclinhh/Awesome-Sign-Language)
- [seshadri-c/awesome-sign-language-understanding](https://github.com/seshadri-c/awesome-sign-language-understanding)
- [guozihang/awesome-continuous-sign-language-recognition](https://github.com/guozihang/awesome-continuous-sign-language-recognition)
- [hsing-wang/Awesome-Sign-Language-Translation](https://github.com/hsing-wang/Awesome-Sign-Language-Translation)
- [biaofuxmu/Awesome-Sign-Language-Translation](https://github.com/biaofuxmu/Awesome-Sign-Language-Translation)
- [BenSaunders27/Awesome-SLP](https://github.com/BenSaunders27/Awesome-SLP)
- [yxyxyyx/awesome-signl-anguage-surveys](https://github.com/yxyxyyx/awesome-signl-anguage-surveys)

What was taken from each, and its licence, is in [`data/sources.yaml`](data/sources.yaml).

## Licence

Data: [CC0 1.0](LICENSE-DATA). Code: [MIT](LICENSE).
