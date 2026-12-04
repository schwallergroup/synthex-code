# Prompt sets

A set guides the model towards one kind of chemistry without changing the
workflow. It is a folder of guidance files, one per task, all optional:

    <name>/plan_next_step.md
    <name>/generate_ops.md
    <name>/critique_reaction.md
    <name>/fallback_strategy.md
    <name>/validate_route.md
    <name>/edit_route_turn.md

A file's text goes into that task's system prompt, after a blank line (or is
the whole system prompt where the task sends none). Tasks without a file keep
the base prompts. Choose a set with `prompts: <name>` in run.yml, or per target
with a `prompts` column in the targets CSV.
