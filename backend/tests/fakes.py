"""Stand-ins for Gemini, so the AI features can be tested without a key."""


class FakeGemini:
    """Gives its answers in order (the last one over and over), and remembers what it was asked."""

    def __init__(self, *answers):
        self._answers = list(answers)
        self.prompts = []

    def ask(self, kind, prompt, shape, source, files=(), asked=""):
        self.prompts.append(prompt)
        return self._answers.pop(0) if len(self._answers) > 1 else self._answers[0]
