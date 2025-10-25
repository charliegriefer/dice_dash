from flask import Flask, make_response, render_template, request

from services.dice_service import DiceService

app = Flask(__name__)

dice_service = DiceService()


@app.route("/")
def main():
    game_state = dice_service.reset_dice()
    return render_template(
        "index.html",
        dice_html=game_state["dice_html"],
        scorecard_html=game_state["scorecard_html"],
        score_totals_html=game_state["score_totals_html"],
    )


@app.route("/roll", methods=["POST"])
def roll():
    game_state = dice_service.roll_dice(request)

    # Check if this is an HTMX request
    is_htmx = request.headers.get("HX-Request") == "true"

    if is_htmx:
        # Use HTMX out-of-band swap to update both dice and scorecard
        # Create response containing both the main content and out-of-band content
        response_html = game_state["dice_html"]

        # Add out-of-band swap for scorecard - preserve the column class
        scorecard_oob = (
            '<div id="scorecard-column" class="col-12 col-xl-7" hx-swap-oob="true">'
        )
        scorecard_oob += game_state["scorecard_html"]
        scorecard_oob += "</div>"

        # Add out-of-band swap for score totals
        score_totals_oob = (
            '<div id="score-totals-wrapper" class="mt-2" hx-swap-oob="true">'
        )
        score_totals_oob += game_state["score_totals_html"]
        score_totals_oob += "</div>"

        # Combine main content and out-of-band content
        response = make_response(response_html + scorecard_oob + score_totals_oob)
        response.headers["Content-Type"] = "text/html"

        return response
    else:
        # Fallback for non-HTMX requests
        return render_template(
            "index.html",
            dice_html=game_state["dice_html"],
            scorecard_html=game_state["scorecard_html"],
            score_totals_html=game_state["score_totals_html"],
        )


@app.route("/reset", methods=["POST"])
def reset():
    game_state = dice_service.reset_dice()
    # For reset, render the whole template again
    return render_template(
        "index.html",
        dice_html=game_state["dice_html"],
        scorecard_html=game_state["scorecard_html"],
        score_totals_html=game_state["score_totals_html"],
    )


@app.route("/select-score", methods=["POST"])
def select_score():
    category_value = request.form.get("category", "")

    if ":" in category_value:
        category, score = category_value.split(":")
        try:
            # Ensure we're passing an integer score
            int_score = int(score)
            dice_service.select_score(category, int_score)
        except ValueError:
            # Invalid score value, continue with game
            pass
        except Exception:
            # Handle other exceptions gracefully
            pass

    # After selecting a score, render the game state
    game_state = dice_service.render_game_state(request)

    # Return the appropriate response
    return render_template(
        "index.html",
        dice_html=game_state["dice_html"],
        scorecard_html=game_state["scorecard_html"],
        score_totals_html=game_state["score_totals_html"],
    )
