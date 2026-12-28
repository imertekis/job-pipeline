# Decisions

Newest last. Each one says what we chose, why, and what would change our mind.

**1. A separate repository that calls the API, not a fork of freehire.** It shows clearly what is ours, and
there is no fork to keep up to date. We would fork only to send a change back to freehire.

**2. A command line tool with SQLite.** One user, one run a day. It works the same on Ubuntu and Windows
and needs no server. A second user would change this.

**3. Full descriptions from `/agent/jobs/search`.** The ordinary search cuts them to about 1,000
characters.

**4. Rules before the model.** Most unwanted jobs can be recognised from fields. Rules are free, instant and
testable.

**5. The model judges, the code calculates.** The model says for each requirement whether the CV covers it
and points at the fact. Python turns that into a number. The same judgement always gives the same score,
the weights can change without paying again, and the missing skills become a table we can query.

**6. Fit is a gate, competition leads the ranking.** Below `min_fit` nothing else can save a job. Above it,
the order follows the person's priorities: low competition, a field with a future, remote or hybrid, fit.

**7. Competition is estimated from who can apply, not from `applied_count`.** That field counts only
freehire users and is almost always zero.

**8. No model writes CV text.** It picks ids. The words, including the special wording for a variant, were
written by the candidate. This removes the whole class of invented CV lines instead of detecting them.

**9. The letter is free text, so it is checked by code and read by the person.** The checker looks for
exactly what would hurt: numbers that are not in the CV and skills the match marked as missing.

**10. No automatic submission.** Application systems forbid it, a wrong answer cannot be taken back, and
fewer, better applications are the point.

**11. Every fixture is invented.** The postings belong to their employers, and freehire's terms do not allow
showing them to others.

**12. `httpx2` instead of `httpx`.** It is the maintained continuation, and the Anthropic SDK already brings
it. Its `MockTransport` replaces a mocking library.

**13. Acceptance tests are written before the code and are read-only for the agent.** Otherwise the one who
writes the code also decides whether it is right.
