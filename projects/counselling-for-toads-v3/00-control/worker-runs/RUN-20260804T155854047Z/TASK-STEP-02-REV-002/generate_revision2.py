from pathlib import Path


source = Path(
    r"E:\IdeaProjects\XunBao-Pictures\ebook-adaptation\projects\counselling-for-toads-v3"
    r"\00-control\worker-runs\RUN-20260804T155103120Z\TASK-STEP-02\generate_step02.py"
).read_text(encoding="utf-8")

# Revision 2 retains the source-revalidated semantic payload and corrects the
# sole content-level validator defect recorded for the failed, unapproved freeze.
needle = '"frozen_artifacts": frozen'
if source.count(needle) != 1:
    raise RuntimeError("expected exactly one failed freeze schema key")
source = source.replace(needle, '"artifacts": frozen')
exec(compile(source, "generate_revision2.py", "exec"), {"__name__": "__main__"})
