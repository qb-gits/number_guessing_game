from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import random

app = Flask(__name__)
app.secret_key = "secret_key"

MAX_ATTEMPTS = 10


def _start_new_game():
    session["number"] = random.randint(1, 100)
    session["attempts"] = 0
    session["guesses"] = []
    session["won"] = False


@app.route("/", methods=["GET", "POST"])
def index():
    if "number" not in session:
        _start_new_game()

    message = ""
    status = ""  # one of: info, low, high, success, error
    last_guess = None
    last_result = None

    if request.method == "POST":
        guess_raw = request.form.get("guess")
        try:
            guess = int(guess_raw)
            if session.get("won"):
                message = "You already won — start a new game."
                status = "info"
            else:
                session["attempts"] += 1

                # Normalize stored guesses (support old integer-only format)
                raw_guesses = session.get("guesses") or []
                guesses = []
                for g in raw_guesses:
                    if isinstance(g, dict) and "value" in g:
                        guesses.append(g)
                    else:
                        try:
                            val = int(g)
                            guesses.append({"value": val, "result": None, "hint": None})
                        except Exception:
                            continue

                # Determine result for this guess
                if guess < session["number"]:
                    message = "Too low!"
                    status = "low"
                    result = "wrong"
                    hint = "low"
                elif guess > session["number"]:
                    message = "Too high!"
                    status = "high"
                    result = "wrong"
                    hint = "high"
                else:
                    message = f"Correct! You guessed the number in {session['attempts']} attempts."
                    status = "success"
                    result = "correct"
                    hint = None
                    session["won"] = True

                # remember last guess/result for small UI helpers
                last_guess = guess
                last_result = result

                # Append or update guess record
                existing_values = [g["value"] for g in guesses]
                if guess in existing_values:
                    for g in guesses:
                        if g["value"] == guess:
                            g["result"] = result
                            g["hint"] = hint
                            break
                else:
                    guesses.append({"value": guess, "result": result, "hint": hint})

                session["guesses"] = guesses

                if session["attempts"] >= MAX_ATTEMPTS and not session.get("won"):
                    message = f"Out of attempts — the number was {session['number']}."
                    status = "error"
                    session["won"] = True

        except (ValueError, TypeError):
            message = "Enter a valid number between 1 and 100."
            status = "error"

    guesses = session.get("guesses", [])
    attempts = session.get("attempts", 0)
    remaining = max(0, MAX_ATTEMPTS - attempts)
    won = session.get("won", False)

    # build quick lookup for template rendering: number -> guess record
    tile_map = {g["value"]: g for g in guesses} if guesses else {}

    # If this is an AJAX request return JSON so client can update UI without reload
    if request.method == "POST" and request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({
            "message": message,
            "status": status,
            "guess": last_guess,
            "result": last_result,
            "guesses": guesses,
            "attempts": attempts,
            "remaining": remaining,
            "won": won,
        })

    return render_template(
        "index.html",
        message=message,
        status=status,
        guesses=guesses,
        attempts=attempts,
        remaining=remaining,
        max_attempts=MAX_ATTEMPTS,
        won=won,
        tile_map=tile_map,
        last_guess=last_guess,
        last_result=last_result,
    )


@app.route("/reset")
def reset():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)