"""The one exception a bad spec raises."""


class SpecError(Exception):
    """One or more problems in the spec, each naming the field it is about."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("\n".join(self.problems))
