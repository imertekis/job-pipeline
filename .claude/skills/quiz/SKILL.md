---
name: quiz
description: Ask me about the code of a task before I merge it, the way an interviewer would.
argument-hint: "[T03]"
disable-model-invocation: true
---

I want to be sure I understand task $ARGUMENTS before I merge it. Do not change any file.

Files in this change: !`git diff main --stat`

Read the diff against main. Then ask me five questions, one at a time, and wait for each answer:

1. What does this change do, in two sentences, to someone who has not seen the project?
2. Why it is built this way and not in the obvious other way.
3. What happens in one specific failure that the code handles.
4. One line or function that I would find hard to explain. Point at it.
5. What I would change if the data were a hundred times bigger, or if one requirement changed.

After each answer, say what was right, what was missing, and the short answer you would give in an
interview. Speak Greek and keep code terms in English. At the end, list the parts I should read again.
