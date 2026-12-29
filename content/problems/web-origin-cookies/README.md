---
name: web-origin-cookies
title: Which cookies go along? (origins and cookie scope)
tags: [web, security, cookies]
difficulty: Beginner
---

## Statement

A browser has the pages of a hundred strangers open at once, and one cookie that says who you are at your bank. Two old rules keep them apart. The first one divides pages by their *origin*: a script may read what comes from its own origin, and nothing else. The second one says which cookies the browser adds to a request. The two rules are not the same, and many holes come from believing that they are.

- `origin(url)` returns the tuple `(scheme, host, port)`, for example `("https", "shop.example", 443)`. If the address names no port, it is 443 for `https` and 80 for `http`.
- `cookies_for(cookies, url)` returns the names of the cookies that go along with a request to this address, as a list.

A `Cookie` is given in the starter. It has a `name`, the `host` that set it, and what the server said about it: `domain`, `path` and `secure`. It goes along if all three of these hold:

1. **Host.** Without a `domain` (it is `None`), the host of the address must be the very host that set the cookie. With one, the host must be the domain itself, or end with a dot and the domain.
2. **Path.** The path of the address is the path of the cookie, or lies below it: `/shop` holds for `/shop` and `/shop/cart`, and not for `/shopping`.
3. **Secure.** A `secure` cookie goes along with `https` only.

### Example

Three cookies of one shop, and four addresses. Look at which cookies go along with each.

```python
jar = [
    Cookie("login", host="shop.example"),
    Cookie("theme", host="shop.example", domain="shop.example"),
    Cookie("cart", host="shop.example", path="/cart", secure=True),
]
for url in (
    "https://shop.example/cart/2",
    "http://shop.example:8080/cartoons",
    "https://blog.shop.example/",
    "https://shop.example@other.example/cart",
):
    print(origin(url), cookies_for(jar, url))
```

```text output
('https', 'shop.example', 443) ['cart', 'login', 'theme']
('http', 'shop.example', 8080) ['login', 'theme']
('https', 'blog.shop.example', 443) ['theme']
('https', 'other.example', 443) []
```

The second address has another origin than the first, and gets the same login. The fourth begins with the name of the shop, and leads somewhere else.

### Rules

- Scheme and host are returned in lower case, and the port as an `int`. Upper and lower case make no difference in host names, in `host` and `domain` of a cookie neither. In paths they do.
- Any other scheme than `http` and `https` raises a `ValueError`, in both functions.
- What stands before an `@` in front of the host is a user name, and not a part of the host.
- An address without a path has the path `/`. What follows a `?` or a `#` does not belong to the path.
- A cookie path that ends with a slash, such as `/shop/`, holds for everything that begins with it, and not for `/shop`.
- A dot at the beginning of `domain` is ignored: `.shop.example` means `shop.example`.
- If the host of the address is a number address such as `10.0.0.1`, only the very same host or domain fits, and no ending of it.
- The port plays no part for cookies.
- Cookies with longer paths come first. Among equally long ones, the order of the list stays.

### Hints

<details>
<summary>Hint 1: do not cut the address yourself</summary>

`urllib.parse.urlsplit(url)` knows about user names, ports, and queries. Its result has `scheme`, `hostname`, `port` and `path`. Which of them can be `None` or empty?

</details>

<details>
<summary>Hint 2: where a name ends</summary>

`"notshop.example".endswith("shop.example")` is true, and so is `"/shopping".startswith("/shop")`. What has to stand at the border in each case?

</details>

<details>
<summary>Hint 3: the order</summary>

`sorted` keeps the order of what is equal. By which number do you sort the cookies that fit?

</details>

## Theory

### Two rules, side by side

| | same origin | cookie |
| --- | --- | --- |
| scheme | must be equal | asked only for `secure` |
| host | must be equal | equal, or a part below the domain |
| port | must be equal | ignored |
| path | ignored | must lie below that of the cookie |

Cookies came first, in 1994, and were made for shopping carts. The origin came soon after, together with scripts. Neither could be changed afterwards without breaking the pages that relied on it.

The table has practical consequences. Two programs on one machine at the ports 80 and 8080 cannot read each other's pages, but both get all cookies of that host. A path does not protect a cookie either: a page under `/blog` cannot see the cookie for `/shop` directly, but it has the same origin, so it can open a page under `/shop` and read what is in there.

### What the rule does not ask

Nothing in `cookies_for` asks which page sent the request. If a page of a stranger contains a form that leads to the bank, the browser adds the bank's cookie. The stranger cannot read the answer, since that has another origin, but the request has been made. This is *cross-site request forgery*. The attribute `SameSite` was added against it: with `Lax`, a cookie goes along with requests from other sites only when somebody follows a link.

## Explanation

Every line of the rules is a mistake that was made somewhere. The dot decides whether `notshop.example` gets the login of `shop.example`. The slash does the same for paths. The user name in front of the `@` was a favorite of false mails, because the eye reads an address from the left and the browser takes the host after the last `@`.

The safest cookie has no `domain`. It sounds as if less was asked for, and it is the strictest choice: only the host that set it gets it back. With a domain, every host below gets it too, also the forgotten test machine that somebody else controls now. A name that begins with `__Host-` makes browsers insist on this: secure, no domain, and the path `/`.

A server must not be able to set a cookie for all of `.example` or `.com`. The rule with the dot does not prevent that. Browsers carry a list of such endings, the *public suffix list*, and refuse the cookie when it is set. It has thousands of entries, because nobody can derive from the name that `co.uk` is one and `shop.uk` is not.

## Afterwards

<details>
<summary>What three things make up the origin of a page?</summary>

Scheme, host and port. The path does not belong to it.

</details>

<details>
<summary>Which hosts get a cookie that was set without a domain, and which with one?</summary>

Without: only the very host that set it. With one: the domain itself and every host below it.

</details>

<details>
<summary>A strange page sends a form to your bank. Does the browser add the bank's cookie?</summary>

By the old rule yes, since it asks only where the request goes and not where it comes from. `SameSite` changes that.

</details>
