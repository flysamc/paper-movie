# Making many acts in parallel

Use this when one approved act exists and several are missing. It needs a tool that can start other agents, and a git repository.
Ask the researcher before you start: several agents use many tokens at once.

## You, the coordinator

1. **Finish everything shared first**: story, colors, symbols, panel pictures, the model act. Commit it. Agents that each change the
   viewer or the settings make conflicts.
2. **Split by place in the code, not by figure.** Two agents should not record inside the same function. Three to six acts per agent.
   Acts that share a calculation go to one agent: it explains the calculation once, and the other acts refer to it.
3. **One working copy per agent**: `python <skill>/scripts/movie.py copies 4` makes four git worktrees with a branch each. This needs a
   commit; say so if the researcher normally decides when to commit.
4. **Write one brief** for all (below) and a short task for each: its copy, its acts with item ids, what to look into.
5. While they work, do not edit their files. If the researcher watches the movie, keep the agents away from that browser.
6. **When an agent reports**: read it, verify surprising claims yourself before you pass them on, merge its branch.
7. **At the end**: run the project's number check; record all acts again in the joined copy (`--view all`); `movie.py story`; look at every
   result step beside the published panel. Remove the copies with `git worktree remove`.
8. Give the researcher one list, most important first. Say what you verified and what only an agent reported.

## The brief

```
You explain a group of plots of the paper "<title>". <Researcher> knows the science and did not write the code.
Each plot = one page with the real analysis steps. The page <model item> is approved: it is your model for depth, tone and structure.

Read first: the project's rules, the paper-movie skill (SKILL.md, references/recording.md), the recording of <model item>,
viewer/project.json, the code that draws your plots, the published figure in viewer/panels/.

Work only in your copy: <path>, branch <name>. Change only <analysis file>, plus a missing color at the end of "groups".
Do not touch the skill, the plotting code, the data or the accepted numbers. Leave code you do not need alone; branches are merged.
Names you add at module level start with your letter.

Known differences between this code and the published figures: <list, or "none known">.

Finish: the number check is unchanged; look at every step with `movie.py shot ITEM STEP out.png`; commit on your branch; do not push,
merge, stash, or start other agents.

Report per plot: question, answer, failed checks and why, the one or two things most worth attention, what you could not verify.
```

Task for each agent: `You are agent B. Your copy: ... Your acts: <item> (panel, function in the code, stored numbers). Look into: ...`
