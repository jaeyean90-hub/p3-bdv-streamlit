"""AI 탭: 윤리 서약 · 팀원별 한 일 · 성찰 · 기여.

팀 Shiny 앱 AI 탭의 문구를 그대로 옮겼다 (tools에서 Shiny 코드의 team_members를 그대로 추출).
내용을 고치려면 아래 MEMBERS만 바꾸면 된다. **굵게**, `코드` 표시를 쓸 수 있다.
"""
import html as html_lib
import re

import streamlit as st

from tabs.style import hero, html, panel, shell, why

ETHICS = 'We understand the rules on data and AI use for this project, including following the license and privacy rules of every dataset we used, understanding all of our code, and knowing that presenting AI output as our own work may be academic misconduct. We certify that we have followed all of them. Any violation is our responsibility, and we agree to receive an F in this course if we have not.'

# 윤리 서약 서명 (팀원 5명)
SIGNATURES = ["Eunsung Kim", "Jeayeun Park", "Ikyeong Yoo", "Nakyung Lee", "Boyoon Lee"]

# (이름, 한 일, 성찰, 기여)
MEMBERS = [
    ('박제연',
     "Based on our team's topic, I planned the overall direction of the analysis: how to transform the given dataset to meet the conditions set by the professor, and what we aimed to obtain from it. Specifically, I asked AI for the code needed to create each figure, and AI debugged the various errors I encountered while analyzing data in R (e.g., a SAS encoding error). Whenever I came across data science concepts I did not understand, I asked AI and learned them as the project progressed.\n\nFor the Python Streamlit app, I proposed my own ideas to make it more advanced than the Shiny version, and AI wrote most of the app code to implement them.",
     'AI implements what I imagine very quickly and quite well, but I felt that it is easy to let AI take away the work of thinking. I spent much of the project on data analysis, and during that process AI sometimes understood what I wanted even more precisely than I did. However, I found that relying on it too much makes it easy to drift away from the main question, because when I use AI actively, my own ideas and the suggestions from AI become mixed together and the core of the work becomes blurred. I learned that I should not hand over the thinking itself to AI, and that I need to lead the work myself.',
     'I was responsible for the data analysis in the Data 2 tab. I set the direction of the analysis to fit our topic with the given dataset, and carried out the overall analysis, covering data cleaning, EDA, PCA, and regression. In the app code, I made simple revisions by adding an insight below each figure and a conclusion to each tab.\n\nI built the Python Streamlit app. Referring to the ideas raised in our meetings, I completed it using AI.'),
    ('이보윤',
     'AI wrote the overall UI and the project overview, and wrote out the formulas used for the indicators. AI proposed logistic regression coefficients as the way to show which weather variables matter most in Step 1 and defined the "low-consumption persistence rate" in Step 2.\n\nI revised Step 3. The initial version contradicted the conclusion of Step 1 (consumption falls when temperatures are low), so I restricted the analysis to the cold season and redefined the score. Also I removed unnecessary elements from the UI that the AI had built.',
     'AI was helpful in drafting the UI and the overall outline of the project. Its suggestion to show variable importance with logistic regression coefficients, together with the low-consumption persistence rate indicator, gave us a structure that could answer the question "which regions should we help first?"\nHowever, the AI\'s initial Step 3 did not fit the overall logic. Step 1 concluded that bottled water consumption falls as temperature falls, yet the initial Step 3 selected regions whose consumption responds weakly when temperature rises. This was a contradiction, so I redesigned Step 3 around the cold season so that Steps 1 to 3 form one consistent line of reasoning.\n\nThrough this, I learned that I had to check the whole analysis for logical consistency. I also learned that AI recommends many useful indicators, but deciding which ones are truly necessary is our job. In addition, I learned that standardizing variables in the Step 1 logistic regression makes coefficients comparable across variables with different units. I also learned that running `predict(type = "response")` on data where only temperature is shifted by +Δ°C lets us build a scenario.',
     'I found the logical conflict between the Step 1 conclusion (lower temperature means higher risk of low consumption) and the initial Step 3 (intervening in regions with weak consumption response to rising temperature) and redesigned Step 3 based on the cold season.'),
    ('유이경',
     '**What the AI did:** Based on my plan, the AI developed the initial version of the PCA application. It featured three tabs: real-time shoe search (using Edge PCA + SVM), selection of the \'K\' value for Pixel PCA, and a performance comparison of three different pipelines. Once I set the direction, the AI wrote the code for the revised tabs. Additionally, the AI optimized the code to reduce computation time, diagnosed the causes of execution errors, explained the computational methods and limitations of each approach, and verified that the intended messaging aligned with the numerical data.\n\n**What I did:** To make this tab deeper than Project 2, I chose the question "what changes when the same PCA receives a different input?" as its theme and structured the tabs around it. I added a "PC Interpretation" tab, which was not present in the initial version, and determined the specific placement and content of the text within the UI.',
     'Initially, I focused solely on achieving a classification accuracy of over 90%. The AI generated the code for that version, and by using Edge PCA combined with an SVM, I reached an accuracy of 88.7%. However, it became clear that surpassing the 90% threshold would be difficult. Consequently, I shifted my objective: instead of fixating on the 90% target, I decided to explore how varying the inputs to the PCA model, while keeping the underlying method constant, would affect the results. Through this, I realized that the PCs that explain the most variance are not necessarily the ones that separate the categories.\n\nThe AI helped me develop functional code for this project. When the PCA calculations and the kNN iteration process in `precompute.R` proved too time-consuming, the AI optimized the code to improve its execution speed. However, the AI could not run the code itself, so some problems appeared only when I ran it, such as an "object not found" error caused by a variable left over from an earlier run. This experience taught me that the efficiency of one\'s work can vary significantly depending on how one utilizes AI.',
     'I took charge of the PCA tab. Using shoe images, I ran `precompute.R`, `pca_tab.R`, and `app.R`, and tested all three tabs by varying the inputs. I also provided feedback to the AI regarding axis labels, font size, and the removal of the "neighboring photos" section.'),
    ('이나경',
     'For the Data 2 tab in the R Shiny app, I developed the presentation of our team’s analysis of water intake among older adults using KNHANES data. I organized the content into EDA, PCA, regression, comparisons across three years, and conclusions. I reviewed whether each figure helped answer our research question and decided which visualizations to keep, simplify, or replace. AI helped generate and revise the Shiny code, connect interactive controls, and troubleshoot errors. I guided the revisions, checked the displayed results, and refined the explanations and layout.\n\nFor the Python Streamlit app, another team member handled the implementation with AI assistance. My main responsibility was the Data 2 content and presentation in the Shiny version.',
     'AI helped me turn existing analysis results into an interactive app and try different ways of presenting them. It was particularly useful for debugging R code and explaining unfamiliar concepts. However, its initial suggestions sometimes included too many graphs, lengthy explanations, and controls that added little value. For example, I noticed that one PCA scatterplot did not communicate a clear message and that the conservative model-selection option repeatedly produced an empty display. I used these observations to guide further revisions.\n\nThrough this process, I learned that a working graph is not necessarily an effective graph. I needed to understand what each figure showed, why it belonged in the app, and how it connected to our question about older adults with low water intake. I also became more careful about distinguishing descriptive patterns from causal claims. AI made implementation faster, but deciding what to emphasize and how to explain the results required my own judgment.',
     'I was responsible for developing and refining the Data 2 tab in the R Shiny app using the team’s analysis results. I organized the sections to follow the analysis report, reviewed the purpose and readability of each figure, and directed revisions to the distributions, PCA plots, and model-result displays. I checked interactive options, identified confusing or unnecessary elements, and simplified the interface for integration with the other tabs. I also refined the explanatory text and conclusions so that the main findings and limitations were easier to understand.'),
    ('김은성',
     'I designed the analytical structure to align with our initial research objectives and planned the overall storyline, flowing from data descriptions and definitions of variables and research goals to factor exploration and conclusions. Instead of using the existing sales-based linear regression model, I adopted a binary logistic regression model to fit our goal of classifying groups into high-risk and normal categories, and I resolved unit scale discrepancies by applying a log transformation. Furthermore, I added negative values to the scenario adjustment range to reflect the finding that risk increases as temperatures drop, and I revised all the content and structure displayed in the UI. AI handled all of the overall coding and pointed out an unexpected multicollinearity issue among the weather variables in the regression model used for the final scenario.',
     'Just as in P2, AI was great at implementing features quickly, but it was up to a human to decide what to keep, what to leave out, and at what level to accept the results. During the analysis, I realized that we could create new indicators to support our findings, and that approaching an analysis with a preconceived (conventional) outcome in mind can create logical gaps in the overall storyline. By carefully reviewing the UI and checking which models were used during the revision process, I was able to organize the equations, clarify how each variable functioned, and deepen both my ability to interpret the model and my understanding of our project.',
     "I took full responsibility for the Data 1 part alongside Boyoon. Also I led the most of team meetings, organized the files, and determined the UI structure to integrate the Data 1/2, PCA, and AI tabs into a single app.R file. Finally, I compiled my teammates' written sections to complete the final version of the R Shiny app."),
]


def fmt(text, empty):
    """줄바꿈마다 문단을 나누고 **굵게**, `코드`만 살린다 (Shiny ai_paragraphs)."""
    paras = [p.strip() for p in re.split(r"\n+", text or "") if p.strip()]
    if not paras:
        return f"<p style='margin:0;color:var(--muted);font-size:13.5px;font-style:italic'>{empty}</p>"
    out = []
    for para in paras:
        p = html_lib.escape(para)
        p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
        p = re.sub(r"`([^`]+)`", r"<code>\1</code>", p)
        out.append(f"<p>{p}</p>")
    return "".join(out)


def sec(title, en, text, empty):
    return (f"<div class='member-sec'><h5>{title}<span class='en'>{en}</span></h5>"
            f"<div class='ai-text'>{fmt(text, empty)}</div></div>")


def render():
    hero("AI Ethics, Contribution & Reflection", "AI를 어떻게 썼고, 각자 무엇을 했는지 기록합니다",
         "AI 활용 윤리 서약과 팀원 5명 각자의 한 일, 성찰, 기여를 한 화면에 정리합니다.",
         [(m[0][0], m[0], "한 일 · 성찰 · 기여") for m in MEMBERS], five=True)
    main, _ = shell(side=False)
    with main:
        with panel("Ethics"):
            html(f"<blockquote class='ai-quote'>{ETHICS}</blockquote><div class='ai-sign'><span class='ai-sign-label'>Signed by</span>"
                 + "".join(f"<span class='ai-sign-name'>{n}</span>" for n in SIGNATURES) + "</div>")
        html("<div style='height:12px'></div>")
        why("팀원별 기록", "팀원마다 한 일, 성찰, 기여를 정리합니다.")
        for name, work, refl, contrib in MEMBERS:
            html(f"<section class='member-card'><div class='member-top'><div class='avatar'>{name[0]}</div>"
                 f"<div class='member-name'>{name}</div></div>"
                 + sec("한 일", "What AI did and what I did", work, "아직 작성되지 않았어요.")
                 + sec("성찰", "Reflection", refl, "아직 작성되지 않았어요. AI가 도와준 점, AI가 틀린 곳, 배운 점을 한두 단락으로 적어 주세요.")
                 + sec("기여", "Contribution", contrib, "아직 작성되지 않았어요. 본인이 정확히 한 일을 적어 주세요.")
                 + "</section>")
