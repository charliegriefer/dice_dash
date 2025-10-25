from collections import Counter


class ScoreService:
    def __init__(self):
        # Dictionary to store the selected scores
        self.scores = {
            # Upper section
            "ones": None,
            "twos": None,
            "threes": None,
            "fours": None,
            "fives": None,
            "sixes": None,
            # Lower section
            "three_of_a_kind": None,
            "four_of_a_kind": None,
            "full_house": None,
            "small_straight": None,
            "large_straight": None,
            "five_kind": None,  # Renamed from "yahtzee"
            "chance": None,
        }
        # Counter for additional Five of a Kind bonuses (after the first one)
        self.five_kind_bonus_count = 0

    def reset_scores(self):
        """Reset all scores to None and reset Five of a Kind bonus counter."""
        for key in self.scores:
            self.scores[key] = None
        self.five_kind_bonus_count = 0

    def calculate_potential_scores(self, dice_values):
        """Calculate potential scores for all categories based on current dice."""
        # Store the current dice values for later use
        self.last_dice_values = dice_values.copy()

        potential_scores = {}

        # Check for Five of a Kind
        counts = Counter(dice_values)
        most_common = counts.most_common()
        is_five_kind = any(count == 5 for val, count in most_common)
        five_kind_value = (
            next((val for val, count in most_common if count == 5), None)
            if is_five_kind
            else None
        )  # Check if this is a bonus Five of a Kind (already scored in Five Kind box)
        is_bonus_five_kind = is_five_kind and self.scores["five_kind"] == 50

        # Upper section (sum of specific numbers)
        category_map = {
            1: "ones",
            2: "twos",
            3: "threes",
            4: "fours",
            5: "fives",
            6: "sixes",
        }

        for i in range(1, 7):
            category = category_map[i]
            potential_scores[category] = sum(d for d in dice_values if d == i)

        # Joker rules handling for bonus Five of a Kind
        if is_bonus_five_kind:
            # If the corresponding upper section is available, it must be used
            if five_kind_value and self.scores[category_map[five_kind_value]] is None:
                # For all other categories, we'll calculate them normally but mark that a joker rule applies
                pass
            else:
                # For lower section, treat as if the category requirements are met
                potential_scores["three_of_a_kind"] = sum(dice_values)
                potential_scores["four_of_a_kind"] = sum(dice_values)
                potential_scores["full_house"] = 25
                potential_scores["small_straight"] = 30
                potential_scores["large_straight"] = 40
                # Chance is always the sum of dice
        else:
            # Normal scoring rules (no bonus Yahtzee)
            # Three of a Kind (at least 3 of the same, sum all dice)
            potential_scores["three_of_a_kind"] = (
                sum(dice_values) if any(count >= 3 for val, count in most_common) else 0
            )

            # Four of a Kind (at least 4 of the same, sum all dice)
            potential_scores["four_of_a_kind"] = (
                sum(dice_values) if any(count >= 4 for val, count in most_common) else 0
            )

            # Full House (exactly 3 of one kind, 2 of another - not 5 of a kind)
            counts_list = [count for val, count in most_common]
            # Check if we have exactly 2 different values with counts of 3 and 2
            is_full_house = len(counts_list) == 2 and (
                (counts_list[0] == 3 and counts_list[1] == 2)
                or (counts_list[0] == 2 and counts_list[1] == 3)
            )
            potential_scores["full_house"] = 25 if is_full_house else 0

            # Small Straight (4 consecutive values)
            sorted_unique = sorted(set(dice_values))
            has_small_straight = False
            for i in range(1, 4):  # Check for 1-2-3-4, 2-3-4-5, or 3-4-5-6
                if all(j in sorted_unique for j in range(i, i + 4)):
                    has_small_straight = True
                    break
            potential_scores["small_straight"] = 30 if has_small_straight else 0

            # Large Straight (5 consecutive values)
            has_large_straight = sorted_unique == [1, 2, 3, 4, 5] or sorted_unique == [
                2,
                3,
                4,
                5,
                6,
            ]
            potential_scores["large_straight"] = 40 if has_large_straight else 0

        # Five of a Kind (all five dice the same)
        potential_scores["five_kind"] = 50 if is_five_kind else 0

        # Chance (sum of all dice) - always the sum of dice
        potential_scores["chance"] = sum(dice_values)

        return potential_scores

    def select_score(self, category, score):
        """Record a score in a specific category."""
        # Check if this is a valid category
        if category not in self.scores:
            return False

        # Check if this category is available (not already scored)
        if self.scores[category] is not None:
            return False

        # Store the score
        self.scores[category] = score

        # If this is a subsequent Five of a Kind and we've already scored the Five of a Kind category with 50
        if category != "five_kind" and score == 50 and self.scores["five_kind"] == 50:
            self.five_kind_bonus_count += 1

        return True

    def is_game_over(self):
        """Check if all categories have been scored."""
        return all(score is not None for score in self.scores.values())

    def calculate_total_score(self):
        """Calculate the total score, including upper section bonus and Yahtzee bonuses."""
        upper_section = ["ones", "twos", "threes", "fours", "fives", "sixes"]
        lower_section = [
            "three_of_a_kind",
            "four_of_a_kind",
            "full_house",
            "small_straight",
            "large_straight",
            "five_kind",
            "chance",
        ]

        upper_total = sum(self.scores[cat] or 0 for cat in upper_section)
        lower_total = sum(self.scores[cat] or 0 for cat in lower_section)
        upper_bonus = 35 if upper_total >= 63 else 0

        # Calculate Five of a Kind bonus (100 points per additional Five of a Kind)
        five_kind_bonus = self.five_kind_bonus_count * 100

        # Calculate total including all bonuses
        total = upper_total + lower_total + upper_bonus + five_kind_bonus

        return {
            "upper_section": upper_total,
            "lower_section": lower_total,
            "upper_bonus": upper_bonus,
            "five_kind_bonus": five_kind_bonus,
            "total": total,
        }

    def render_scorecard(self, dice_values, selected_category=None):
        """Render the HTML for the scorecard."""
        potential_scores = self.calculate_potential_scores(dice_values)

        html = '<div class="scorecard-container">'
        html += '<h3 class="text-center mb-3">Scorecard</h3>'

        # Calculate upper section progress
        upper_section = ["ones", "twos", "threes", "fours", "fives", "sixes"]
        upper_total = sum(self.scores[cat] or 0 for cat in upper_section)
        upper_target = 63

        # Calculate expected upper section values
        expected = {
            "ones": 3,  # 3 points (three 1's)
            "twos": 6,  # 6 points (three 2's)
            "threes": 9,  # 9 points (three 3's)
            "fours": 12,  # 12 points (three 4's)
            "fives": 15,  # 15 points (three 5's)
            "sixes": 18,  # 18 points (three 6's)
        }

        # Calculate upper section progress vs. expected
        remaining_boxes = sum(1 for cat in upper_section if self.scores[cat] is None)
        if remaining_boxes > 0:
            # Calculate points needed from remaining boxes
            expected_remaining = sum(
                expected[cat] for cat in upper_section if self.scores[cat] is None
            )
            actual_needed = max(0, upper_target - upper_total)
            difference = expected_remaining - actual_needed
            progress_text = f"{upper_total}/63 points"

            if difference > 0:
                progress_class = "text-success"
                progress_diff = f"+{difference}"
            elif difference < 0:
                progress_class = "text-danger"
                progress_diff = str(difference)
            else:
                progress_class = ""
                progress_diff = "±0"

            progress_html = (
                f' <span class="upper-bonus-progress">({progress_text} '
                f'<span class="{progress_class}">{progress_diff}</span>)</span>'
            )
        else:
            # All upper section filled
            bonus = "Yes! +35 points" if upper_total >= upper_target else "No bonus"
            progress_class = (
                "text-success" if upper_total >= upper_target else "text-danger"
            )
            progress_html = (
                f' <span class="upper-bonus-progress {progress_class}">({bonus})</span>'
            )

        # Upper Section with progress
        html += '<div class="card mb-3">'
        html += '<div class="card-header bg-light d-flex justify-content-between">'
        html += f'<span>Upper Section</span><span class="bonus-info">Bonus at 63{progress_html}</span></div>'
        html += '<div class="card-body">'
        html += '<div class="row g-2">'

        for category in ["ones", "twos", "threes", "fours", "fives", "sixes"]:
            display_name = category.capitalize()
            score_value = self.scores[category]
            potential_value = potential_scores[category]

            html += self._render_score_button(
                category, display_name, score_value, potential_value
            )

        html += "</div>"  # End row
        html += "</div>"  # End card-body
        html += "</div>"  # End card

        # Lower Section
        html += '<div class="card">'
        html += '<div class="card-header bg-light">Lower Section</div>'
        html += '<div class="card-body">'
        html += '<div class="row g-2">'

        lower_categories = {
            "three_of_a_kind": "Three of a Kind",
            "four_of_a_kind": "Four of a Kind",
            "full_house": "Full House",
            "small_straight": "Small Straight",
            "large_straight": "Large Straight",
            "five_kind": "Five of a Kind",
            "chance": "Chance",
        }

        for category, display_name in lower_categories.items():
            score_value = self.scores[category]
            potential_value = potential_scores[category]

            html += self._render_score_button(
                category, display_name, score_value, potential_value
            )

        html += "</div>"  # End row
        html += "</div>"  # End card-body
        html += "</div>"  # End card

        html += "</div>"  # End scorecard-container
        return html

    def render_score_totals(self):
        """Render the totals section of the scorecard."""
        if not any(score is not None for score in self.scores.values()):
            return ""

        totals = self.calculate_total_score()
        html = '<div class="score-totals card mt-2">'
        html += '<div class="card-body py-2">'

        html += '<div class="d-flex justify-content-between">'
        html += (
            f'<strong>Upper Section:</strong> <span>{totals["upper_section"]}</span>'
        )
        html += "</div>"

        html += '<div class="d-flex justify-content-between">'
        html += f'<strong>Upper Bonus:</strong> <span>{totals["upper_bonus"]}</span>'
        html += "</div>"

        html += '<div class="d-flex justify-content-between">'
        html += (
            f'<strong>Lower Section:</strong> <span>{totals["lower_section"]}</span>'
        )
        html += "</div>"

        # Show Five of a Kind bonus if any
        if self.five_kind_bonus_count > 0:
            html += '<div class="d-flex justify-content-between">'
            html += (
                f"<strong>Five of a Kind Bonus ({self.five_kind_bonus_count}x):</strong> "
                f'<span>{totals["five_kind_bonus"]}</span>'
            )
            html += "</div>"

        html += '<div class="d-flex justify-content-between fw-bold">'
        html += f'<strong>Total Score:</strong> <span>{totals["total"]}</span>'
        html += "</div>"

        html += "</div>"  # End card-body
        html += "</div>"  # End card
        return html

    def _render_score_button(
        self, category, display_name, score_value, potential_value
    ):
        """Render a single score button/cell."""
        if score_value is not None:
            # Already scored - show as locked
            return f"""
                <div class="col-lg-4 col-md-6 col-sm-6 col-6 px-2">
                    <div class="score-box scored p-2">
                        <div class="d-flex justify-content-between align-items-center">
                            <div>{display_name}</div>
                            <div class="score-value">{score_value}</div>
                        </div>
                    </div>
                </div>
            """
        else:
            # Check if this is a joker score (Yahtzee bonus)
            joker_hint = ""

            # If we have a Five of a Kind and already scored it with 50
            # Use the stored last dice values
            counts = (
                Counter(self.last_dice_values)
                if hasattr(self, "last_dice_values")
                else Counter()
            )
            most_common = counts.most_common()
            is_five_kind = any(count == 5 for val, count in most_common)
            is_bonus_five_kind = is_five_kind and self.scores["five_kind"] == 50

            if is_bonus_five_kind:
                joker_hint = '<div class="text-success small">Joker Rule</div>'

            # Not yet scored - show potential score with select button
            return f"""
                <div class="col-lg-4 col-md-6 col-sm-6 col-6 px-2">
                    <div class="score-box potential p-2">
                        <div class="d-flex justify-content-between align-items-center">
                            <div>{display_name}</div>
                            <div class="potential-score">{potential_value}</div>
                        </div>
                        {joker_hint}
                        <form hx-post="/select-score" hx-target="body" hx-swap="innerHTML" class="d-inline">
                            <input type="hidden" name="category" value="{category}:{potential_value}">
                            <button type="submit" class="btn btn-sm btn-outline-primary mt-1 select-score-btn"
                                   hx-indicator="#score-selection-indicator">
                                Select
                            </button>
                        </form>
                    </div>
                </div>
            """
