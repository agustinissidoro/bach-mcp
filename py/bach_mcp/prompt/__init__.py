"""What the model reads, besides the tools: the same for Claude and for the local model.

    skill.py + BACH_SKILL.md   the skill, in parts per mode
    modes.py                   /score and /algo: the prefixes, and the tools each mode gets
    docs.py + docs/            the docs (RAG), copied to <playground>/context/docs; added to the message that
                               names one, from the folders the instance's profile lists

Imports tools/ only for the names of the tools.
"""
