The tests ask your function `answer`, and then start the program and ask it as a browser does.

| Address | Status | Kind | What comes |
| --- | --- | --- | --- |
| `/` | 200 | `text/html` | The page with the form, and below it the ten most frequent words, each with its count |
| `/?word=Alice` | 200 | `text/html` | The same page, and between the form and the list a sentence with the word and how often it occurs |
| `/words/alice` | 200 | `application/json` | `{"word": "alice", "count": 386}` |
| `/words/dragon` | 404 | `application/json` | `{"word": "dragon", "count": 0}` |
| anything else | 404 | `text/plain` | whatever you like |

- On the page the number stands behind its word, as in `alice 386` or `alice occurs 386 times`.
- Capitals make no difference, in either place.
- In the list the largest count comes first, and among equal ones the alphabet.
- An address can have signs written with `%`: `/words/don%27t` asks for `don't`.
- What somebody types is shown as it was typed. `<img src=x>` must not become a picture.
