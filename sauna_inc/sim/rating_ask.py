"""App Store の評価のお願いを、いつ出すか。

うれしい場面の直後に、それぞれ 1 度だけ:
  hat  … ムシュランで初めてハットを取った発表のあと
  year … 2 年目からの、黒字で終えた年のまとめのあと
出すかどうかを最後に決めるのは iOS（1 人につき年 3 回まで）。ここは「出してよい」場面を選ぶだけ。
"""

MOMENTS = ("hat", "year")


def moment(result, asked):
    """発表の結果 result を見て、お願いする場面のキーを返す。まだなら None。asked はもうお願いした場面。"""
    if "hat" not in asked and result.get("hats", 0) > 0:
        return "hat"
    report = result.get("report")
    if "year" not in asked and result.get("year", 0) >= 2 and report and report.get("profit", 0) > 0:
        return "year"
    return None
