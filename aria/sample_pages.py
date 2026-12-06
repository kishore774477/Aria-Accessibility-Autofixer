"""Bundled sample HTML pages with deliberately injected accessibility
issues, used by the dashboard's "try a sample" picker and by
evaluate.py's held-out detection check (ground truth below)."""

SAMPLE_PAGES = {
    "blog_post": """<!DOCTYPE html>
<html>
<head><title>My Travel Blog</title></head>
<body>
<h1>A Week in Kerala</h1>
<img src="backwaters-sunset.jpg">
<p style="color:#999999;background-color:#ffffff">The backwaters were stunning at sunset.</p>
<h3>Photos</h3>
<img src="houseboat.jpg" alt="Houseboat on the backwaters">
<a href="/gallery"></a>
</body>
</html>""",

    "login_form": """<!DOCTYPE html>
<html lang="en">
<head><title>Sign In</title></head>
<body>
<h1>Sign In</h1>
<form>
<label for="u">Username</label>
<input id="u" name="username" type="text">
<input type="text" name="password_field" placeholder="Password">
<button></button>
</form>
</body>
</html>""",

    "product_page": """<!DOCTYPE html>
<html>
<body>
<h2>Wireless Headphones</h2>
<img src="headphones-black.jpg">
<p style="color:#aaaaaa;background-color:#eeeeee">Only 3 left in stock!</p>
<button aria-label="Add to cart">Add to cart</button>
<a href="/reviews">See reviews</a>
</body>
</html>""",
}

# Ground truth: expected set of check names present in each sample, used
# by evaluate.py to measure real detection precision/recall, not assume it.
SAMPLE_GROUND_TRUTH = {
    "blog_post": {"missing_alt", "low_contrast", "empty_control", "missing_lang", "heading_skip"},
    "login_form": {"unlabeled_input", "empty_control"},
    "product_page": {"missing_alt", "low_contrast", "missing_lang", "missing_title"},
}
