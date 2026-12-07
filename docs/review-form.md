# The review form

Friends testing Masterwork fill in a short Google Form once, after their first finished package. This file keeps a copy of what the form asks and how its answers are published, so anyone can check both. The measures it feeds are "Friends tried it" and "Friends liked it" in the [scorecard](scorecard.md).

## Settings

- Collect email addresses: **Do not collect**.
- Limit to 1 response: **off**. It would make respondents sign in.
- Allow response editing: **off**. Send responders a copy: **off**.
- Responses go to a Google Sheet that only the author can open.

## Title

Masterwork Review Form

## Description

> Please fill this in once, after you finish your first package with Masterwork: that is, when `/masterwork:build-package` or `/masterwork:finish-package` has written your project documents. It takes about two minutes and has four questions.
>
> Your answers are anonymous. The form does not ask you to sign in and does not collect your email address. Google records when each response was sent, and that time is never published. Results are published in the project's scorecard only once 5 or more responses are in, and then only as the number of each grade and the middle (median) value of each score.
>
> Please put no names and nothing about your project here. To describe a problem or ask for something, open a feedback issue instead: https://github.com/edward-sf/Masterwork/issues/new?template=feedback.yml

## Questions

All four are required.

1. **Overall, how would you grade Masterwork?**
   Multiple choice: Recommend / Good / Needs work / Not for me

2. **Shaping value: Did shaping the change with the Roles improve the outcomes?**
   Linear scale 1 to 5.
   1: Shaping added nothing over just building it
   5: Shaping changed what got built, for the better

3. **Friction: How much did Masterwork get in your way?**
   Linear scale 1 to 5.
   1: It got in the way throughout.
   5: It never got in the way.

4. **How much would you rely on the points where Masterwork stops to check?**
   Help text: These are the security and privacy screening, the questions it asks you before going on, and your approval before it writes anything into your project.
   Linear scale 1 to 5.
   1: I'd skip them if I could.
   5: I'd rely on them.

Question 4 measures trust in the gates. Every scale points the same way, so 5 is always the good end. There is no free text: anything a friend wants to say in words goes to a feedback issue.

## Confirmation message

> Thank you. If something went wrong or you have an idea, a feedback issue is the place for it: https://github.com/edward-sf/Masterwork/issues/new?template=feedback.yml

## How results are published

- Nothing is published until at least 5 responses are in.
- Then only the count for each grade and the median of each score, with the number of responses.
- Never a single response, and never a timestamp.
- "Friends tried it" counts responses, self-reported, because an anonymous form cannot tell whether one person answered twice.
