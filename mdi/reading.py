"""Reader-facing text for the v1 rules. Original versioned records stay intact."""

NAMES = dict(
    I="Internal",
    E="External",
    T="Technical",
    C="Conceptual",
    N="Neutral",
    D="Disinterest",
)

GUIDE = {
    "primary-model-v1": {
        "purpose": (
            "What can I learn from my results?",
            "Your answers show what draws you to the subject you chose and what puts you off. "
            "Your profile describes how you feel about that subject today. It cannot tell you "
            "how good you are at it or which career you should choose.",
        ),
        "dimensions": (
            "What do the four dimensions mean?",
            "Origin means why you’re interested. You might enjoy the subject itself (Internal, I) "
            "or value what it helps you achieve (External, E). Focus means which aspects interest "
            "you. You might enjoy specific topics and activities (Technical, T) or the bigger "
            "ideas behind them (Conceptual, C). You can score highly on all four.",
        ),
        "question_bank": (
            "Why do I see different statements each time?",
            "The main quiz has 64 statements in pairs. Each dimension has eight pairs. "
            "Four pairs describe interest and four describe a lack of interest. "
            "For a new quiz, MDI randomly chooses one statement from each pair and mixes "
            "the 32 choices together. The other 32 stay available for future quizzes. "
            "Resuming or copying a quiz keeps your statements in the same order.",
        ),
        "answers": (
            "How do my answers become scores?",
            "Move the slider or type any whole number from −100 to +100. The five marks are "
            "Strongly disagree (−100), Disagree (−50), Neutral (0), Agree (+50) and Strongly agree (+100). "
            "Choose zero if you mean neutral. Leaving a question blank gives no answer. "
            "For a direct statement, your number counts as entered. For a reverse statement, "
            "the sign flips. For example, agreeing at +60 that a subject bores you counts as −60 "
            "towards interest. Adding the eight answers after this step gives each dimension a score "
            "from −800 to +800.",
        ),
        "relationship": (
            "What does my overall score mean?",
            "Add your four scores together (R = I + E + T + C). The total ranges from −3,200 to +3,200. "
            "Above zero means your answers lean towards the subject. Below zero means they lean away. "
            "At zero, positive and negative scores may have cancelled each other out. For example, "
            "+200 and −200 add up to zero even if you feel strongly about both.",
        ),
        "metres": (
            "How do I read the bars?",
            "Each bar starts at zero. A green bar goes right for a positive score and a red bar goes "
            "left for a negative score. Grey marks zero. Divide your score by 800 and multiply by 100 "
            "to get the percentage. For example, −400 gives −50%. Each bar has its own scale "
            "from −100% to +100%, so the percentages don’t need to add up to 100%.",
        ),
        "archetypes": (
            "Why do I have more than one archetype?",
            "An archetype is a name for the order of your four scores, highest first. "
            "For example, ITEC means Internal came first, followed by Technical, External and Conceptual. "
            "A score of −10 ranks above −100. Equal scores share a rank, so their letters can swap places. "
            "You’ll see every order that fits, with no favourite. If all four scores tie, all 24 fit.",
        ),
        "polarity": (
            "What does polarity tell me?",
            "Polarity shows how evenly your positive and negative scores balance. "
            "For example, +50 and −50 give 100% polarity, just like +500 and −500. "
            "MDI checks your reasons (Origin, I and E), your interests (Focus, T and C) and all four "
            "scores together (Overall). Without both signs you’ll see 0.00% (Unpolarised). "
            "Otherwise, add the positive scores (tP) and the negative scores (tN), keeping their signs. "
            "Polarity = (1 − |tP + tN| ÷ (tP − tN)) × 100. "
            "Up to 25% is Somewhat polarised, above 25% to 50% is Polarised, above 50% to 75% is "
            "Quite polarised and above 75% is Very polarised. MDI chooses the label before rounding.",
        ),
        "supplementary_trigger": (
            "When can I take the extra quiz?",
            "You can take it when each of your four scores falls between −100 and +100, including both ends. "
            "An overall score of zero alone doesn’t qualify. You can skip the extra quiz or come back "
            "to it later through Data while it’s unfinished.",
        ),
    },
    "supplementary-model-v1": {
        "purpose": (
            "How do neutrality and disinterest differ?",
            "You might see reasons both for and against a subject and feel pulled equally in both "
            "directions (neutrality). Or you might feel little interest in it either way (disinterest). "
            "The extra quiz helps you explore which description fits your answers.",
        ),
        "selection": (
            "What’s in the extra quiz?",
            "You’ll see 16 statements in random order, eight about neutrality and eight about disinterest. "
            "MDI chooses one statement from each of 16 pairs. Each group has four direct pairs and four "
            "reverse pairs. You’ll see the same statements when you resume.",
        ),
        "scoring": (
            "Will the extra quiz change my main results?",
            "No. You get two separate scores, one for neutrality (N) and one for disinterest (D). "
            "Each adds up eight answers after reversing the sign where needed. Each ranges from −800 "
            "to +800. Your four main scores, overall result, archetypes and polarity stay the same.",
        ),
        "classification": (
            "How do I read my extra results?",
            "If one score is positive and higher than the other, your answers lean more towards that "
            "description. Equal positive scores mean both descriptions fit equally well (Mixed). "
            "If both scores are zero or below, neither description stands out (Inconclusive). "
            "These labels only describe your answers about this subject.",
        ),
    },
}


def explain(entry):
    title, body = GUIDE.get(entry.model_version_id, {}).get(
        entry.section_key, (entry.title, entry.body)
    )
    return {"title": title, "body": body}
