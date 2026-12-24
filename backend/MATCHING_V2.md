# Matching v2 experiment

Run from the backend directory with Python 3.12.

```sh
python -m tools.compare_matching --show
python -m tools.compare_matching --years 0 --show
python -m tools.compare_matching --years 0 --examples
python -m pytest -q tests/test_matching_v2.py tests/test_scoring.py
```

## Preview on the Resume page

The dashboard, digest and stored scores still use v1. Choose an occupation on a resume and select **Compare matches**. Preview uses the selected target and the last saved filters. Save remembers the target in that resume’s existing preferences JSON. Clear the selection and save to remove it. No schema migration is needed. Deploy frontend and backend together only after review.

The authenticated GET /resumes/{resume_id}/compare?target=admin compares up to 20 saved regular dashboard results with up to 20 on-demand v2 results. It checks ownership, excludes marked, closed and startup jobs, honors saved filters, and does not mark jobs seen. Preview uses the cached index. Results can differ after a crawl or before the next v1 refresh. The index supplies flat skill tags and title tags, so alternative, mandatory and preferred groups in the offline examples are not available in this preview. Scores use separate badge scales.

The offline commands above need no database and write no data.

## Results

Each cell counts titles assigned to the target family among the first ten returned jobs. The denominator shrinks if fewer results survive. This measures title alignment only. The same classifier helps rank and count titles, so these numbers cannot establish accuracy or hiring outcomes.

| Synthetic profile | Experience | Current | Title change alone | Initial v2 | Revised v2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Backend | 0 | 1/10 | 1/10 | 3/7 | 4/7 |
| Admin | 0 | 0/10 | 9/10 | 8/10 | 8/10 |
| Backend | 2 | 1/10 | 1/10 | 5/10 | 6/10 |
| Admin | 2 | 0/10 | 8/10 | 10/10 | 10/10 |

Most of the administrator improvement comes from admitting administrator titles. At zero years this smaller change beats the full experiment on the title metric. The backend profile still has limited coverage. Keep the experiment offline until independent relevance judgments support a change.

## Entry-level checks

The revised zero-year backend results replace a general Systems Engineer posting with Backend Engineer - Infrastructure. One adjacent full-stack role and six stretches remain. For two years of experience, the revised scorer returns 13 roles overall, down from 14. The initial v2 column records commit 631265f. The 100 postings and synthetic profiles did not change.

* Generic systems and infrastructure roles need evidence of a shared programming language, server technology and database in separate groups to appear for backend. A backend posting with ten or more groups and that evidence can remain a stretch at 20–24% coverage.
* A junior title fills in missing experience only. Stated requirements take precedence. For zero years, explicit two- and three-year requirements cap scores at 0.49 and 0.45 respectively. Senior titles receive an additional ceiling when the implied gap reaches three years. Missing all listed programming languages caps a development role at stretch.
* The examples command separately scores eight more public postings using manually summarized technical criteria and source URLs. At zero years, D3 reaches Excellent, Affirm stays hidden with one of five groups covered, Wurl stays a stretch and both senior controls are excluded. These examples were inspected during development. They omit some qualifications, including internship history, location and graduation windows, so even a perfect technical score needs review.

## Inputs and limitations

The 100 JSON lines contain distinct public Greenhouse posting URLs, titles, companies and derived signals. They are a fixed convenience sample across software, IT, infrastructure and commercial searches. Listings can expire. Some employers post similar roles at multiple URLs. No private profiles, posting descriptions or application data are included.

The sample uses the existing skill dictionary over posting text. Lines or sections labeled preferred, desirable, bonus points, a plus or nice to have contributed optional skills. Simple two-skill alternatives were grouped when directly joined by “or”. Other mentions may be company background or incidental tools. Years come from nonoptional bullet text excluding age clauses, falling back to title estimates. Review the source URLs before treating tags as requirements. No manually verified mandatory groups were assigned in this sample.

The CLI compares the existing title filter and top_matches, an admin default expansion with the current scorer, and the new ranker. All runs use the same fixed inputs, synthetic skills and intern exclusion. For v1 the comparison flattens alternatives and calculates IDF over this sample. The benchmark isolates title and scoring behavior. It omits geography, degree, employer limits, application history and startup partitioning. The score floor also changes, so inspect returned counts. The sample informed tuning and is not a holdout.

## Ranking policy

1. Supply an explicit target per profile. Admin defaults expand only when no explicit include list exists. Exclusions still win. Unmet confirmed mandatory groups and hard experience gaps of four years or more reject a candidate. Soft estimates reduce rank without that veto.
2. Each requirement group needs one matching skill. Score coverage, occupation, experience, core technologies and preferences with weights 35, 30, 20, 10 and 5. Omit missing components and normalize. The fixture uses title skills as core signals. A missing résumé keyword alone is insufficient evidence of a mandatory disqualification.
3. Apply the lowest applicable ceiling. Different occupations and very weak skill overlap stay below 0.35. A same-family role with two or more matched groups and 25–39% coverage may remain a stretch. Sparse evidence, a two-year experience gap or incomplete core coverage prevent a strong badge. Bands start at 0.35, 0.50, 0.65 and 0.80.

Before rollout, label a separate sample without looking at scores, check rejected jobs for false negatives and compare both precision and available job count. Preserve explicit filters, add per-résumé targeting and structured requirements to ingestion, and version scores and badges together.
