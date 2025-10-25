import random

from flask import url_for

from services.score_service import ScoreService


class DiceService:
    def __init__(self):
        self.roll_count = 0
        self.max_rolls = 3
        self.dice_values = [1, 1, 1, 1, 1]  # Initial values of all dice
        self.score_service = ScoreService()

    def reset_dice(self):
        self.roll_count = 0
        self.dice_values = [1, 1, 1, 1, 1]
        self.score_service.reset_scores()

        # Render dice area - wrapped in a content div for HTMX updates
        dice_html = '<div id="dice-content">'
        dice_html += '<div id="dice-container" class="d-flex justify-content-center">'
        for i in range(1, 6):
            dice_html += f"""
                <div class="die-container text-center mx-2">
                    <div id="die_{i}" class="die mb-2">
                        <img src="{url_for('static', filename=f'images/dice/die_1.png')}" alt="1">
                    </div>
                </div>
            """
        dice_html += "</div>"
        dice_html += self.render_roll_counter()
        # Don't include holds for the start button since there aren't any checkboxes yet
        start_btn = self.get_btn("Start", disabled="", include_holds=False)
        dice_html += f'<div class="text-center mt-3">{start_btn}</div>'
        dice_html += "</div>"

        # Render empty scorecard for initial state
        scorecard_html = '<div class="scorecard-container">'
        scorecard_html += '<h3 class="text-center mb-3">Scorecard</h3>'
        scorecard_html += (
            '<p class="text-center text-muted">Roll dice to see potential scores</p>'
        )
        scorecard_html += "</div>"

        # Score totals are empty at the start
        score_totals_html = ""

        return {
            "dice_html": dice_html,
            "scorecard_html": scorecard_html,
            "score_totals_html": score_totals_html,
        }

    def render_roll_counter(self):
        html = '<div class="roll-counter d-flex justify-content-center mt-3 mb-2">'
        for i in range(1, self.max_rolls + 1):
            active_class = "active" if i <= self.roll_count else ""
            html += f'<div class="roll-dot {active_class}"></div>'
        html += "</div>"
        return html

    def roll_dice(self, request):
        # Increment roll count (first click is "Start" which counts as roll 1)
        self.roll_count += 1

        # Get values of held dice
        held_values = {}
        for hold_value in request.form.getlist("holds"):
            # Split the value which is in format "position:value"
            if ":" in hold_value:
                pos, val = hold_value.split(":")
                held_values[int(pos)] = int(val)

        # Roll or keep dice based on holds - maintaining margin for alignment
        dice_html = '<div id="dice-content">'
        dice_html += '<div id="dice-container" class="d-flex justify-content-center">'
        for i in range(1, 6):
            # Use the held value if this die is held, otherwise roll a new value
            if i in held_values:
                die_value = held_values[i]
                is_held = "checked"
                die_class = "die held mb-2"
            else:
                die_value = random.randint(1, 6)
                is_held = ""
                die_class = "die mb-2"

            # Store the value for next roll
            self.dice_values[i - 1] = die_value

            dice_html += f"""
                <div class="die-container text-center mx-2">
                    <div id="die_{i}" class="{die_class}" onclick="document.getElementById('hold_{i}').click();" style="cursor: pointer;">
                        <img src="{url_for('static', filename=f'images/dice/die_{die_value}.png')}"
                            alt="{die_value}">
                    </div>
                    <div class="hold-control">
                        <input
                            name="holds"
                            type="checkbox"
                            id="hold_{i}"
                            class="form-check-input hold-checkbox"
                            value="{i}:{die_value}"
                            {is_held} />
                        <label for="hold_{i}" class="form-check-label">Hold</label>
                    </div>
                </div>
            """
        dice_html += "</div>"

        # Add roll counter
        dice_html += self.render_roll_counter()

        # Add button - disable if max rolls reached
        button_label = "Roll"
        disabled = ""
        if self.roll_count >= self.max_rolls:
            disabled = "disabled"
            button_label = "Max Rolls"

        dice_html += (
            '<div class="text-center mt-3">'
            + self.get_btn(button_label, disabled)
            + "</div>"
        )

        # Generate the score totals HTML (but don't add it to dice_html)
        score_totals_html = self.score_service.render_score_totals()

        dice_html += "</div>"

        # After 3 rolls, don't add any additional button
        # The player must choose a score category to continue

        # Render scorecard separately
        scorecard_html = self.score_service.render_scorecard(self.dice_values)

        return {
            "dice_html": dice_html,
            "scorecard_html": scorecard_html,
            "score_totals_html": score_totals_html,
        }

    def get_btn(self, label, disabled="", include_holds=True):
        # Only include the hx-include attribute when there are holds checkboxes present
        include_attr = "hx-include=\"[name='holds']\"" if include_holds else ""

        return f"""
            <button
                hx-post="/roll"
                hx-trigger="click"
                hx-target="#dice-content"
                hx-swap="outerHTML"
                {include_attr}
                class="btn btn-primary"
                {disabled}>
                {label}
            </button>
        """

    def get_reset_btn(self):
        return """
            <button
                hx-post="/reset"
                hx-trigger="click"
                hx-target="body"
                hx-swap="outerHTML"
                class="btn btn-secondary">
                New Game
            </button>
        """

    def select_score(self, category, score):
        """Select a score category and reset for next turn."""
        # Make sure we have a valid score
        if not isinstance(score, int):
            return False

        # Process the score selection
        result = self.score_service.select_score(category, score)

        if result:
            # Reset roll count for the next turn
            self.roll_count = 0
            return True
        return False

    def render_game_state(self, request):
        """Render the current game state after selecting a score."""
        dice_html = '<div id="dice-content">'
        dice_html += '<div id="dice-container" class="d-flex justify-content-center">'

        # Keep the current dice values but reset holds
        for i, die_value in enumerate(self.dice_values, 1):
            # Only add click handler and hold controls if we're after the first roll
            if self.roll_count > 0:
                dice_html += f"""
                    <div class="die-container text-center mx-2">
                        <div id="die_{i}" class="die mb-2" onclick="document.getElementById('hold_{i}').click();" style="cursor: pointer;">
                            <img src="{url_for('static', filename=f'images/dice/die_{die_value}.png')}"
                                alt="{die_value}">
                        </div>
                        <div class="hold-control">
                            <input
                                name="holds"
                                type="checkbox"
                                id="hold_{i}"
                                class="form-check-input hold-checkbox"
                                value="{i}:{die_value}" />
                            <label for="hold_{i}" class="form-check-label">Hold</label>
                        </div>
                    </div>
                """
            else:
                # No hold controls at the beginning of a turn
                dice_html += f"""
                    <div class="die-container text-center mx-2">
                        <div id="die_{i}" class="die mb-2">
                            <img src="{url_for('static', filename=f'images/dice/die_{die_value}.png')}"
                                alt="{die_value}">
                        </div>
                    </div>
                """
        dice_html += "</div>"

        # Add roll counter (reset to 0)
        dice_html += self.render_roll_counter()

        # Check if the game is over
        if self.score_service.is_game_over():
            totals = self.score_service.calculate_total_score()

            dice_html += '<div class="alert alert-success text-center mt-3">'
            dice_html += f'<h4>Game Over! Final Score: {totals["total"]}</h4>'
            dice_html += "</div>"
            dice_html += (
                '<div class="text-center mt-2">' + self.get_reset_btn() + "</div>"
            )
        else:
            # Add button for next roll
            dice_html += (
                '<div class="text-center mt-3">' + self.get_btn("Roll") + "</div>"
            )

        # Generate the score totals HTML (but don't add it to dice_html)
        score_totals_html = self.score_service.render_score_totals()

        dice_html += "</div>"

        # Render scorecard separately
        scorecard_html = self.score_service.render_scorecard(self.dice_values)

        return {
            "dice_html": dice_html,
            "scorecard_html": scorecard_html,
            "score_totals_html": score_totals_html,
        }
