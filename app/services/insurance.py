"""Partner product snapshot, checked against the linked official introduction.

This is display data, not a live quote or an insurance enrollment integration.
Update the values and checked_on together when the official product changes.
"""

PRODUCT = {
    'insurer': 'A 손해보험',
    'name': '[제휴] 원데이 전동킥보드(PM) 보험',
    'source_url': 'https://m.hanainsure.co.kr/honeQ/product/kickboard/kickboardIntro',
    'checked_on': '2026-12-02',
    'age': '만 19세 ~ 만 60세',
    'period': '1일',
    'payment': '일시납',
    'example_premium': '1,480원',
    'coverages': [
        {'name': 'PM 탑승중 상해사망', 'description': '보험기간 중 PM 탑승 중 상해로 사망한 경우 보장합니다.', 'amount': '2,000만원'},
        {'name': 'PM 탑승중 상해후유장해', 'description': 'PM 탑승 중 상해로 후유장해가 발생하면 가입금액에 약관상 장해지급률을 곱해 지급합니다.', 'amount': '2,000만원'},
        {'name': 'PM 배상책임', 'description': 'PM 탑승 중 사고로 타인의 신체·재물에 발생한 법률상 배상책임을 보장합니다. 자기부담금 5만원을 공제합니다.', 'amount': '500만원'},
        {'name': '골절진단비', 'description': '보험기간 중 상해로 골절 진단을 받은 경우 보장합니다. 치아파절은 제외합니다.', 'amount': '30만원'},
        {'name': '골절수술비', 'description': '상해로 인한 골절을 직접 치료하기 위해 수술을 받은 경우 보장합니다.', 'amount': '30만원'},
        {'name': '상해입원일당', 'description': '상해로 입원하면 1일당 가입금액을 지급합니다. 보장일수는 1일 ~ 180일입니다.', 'amount': '1만원'},
    ],
    'notices': [
        {'title': '가입 전 확인', 'text': '가입 전 상품설명서와 약관을 읽어주세요. 필요한 상품 정보를 안내받고 설명을 요청할 수 있습니다. 순수보장형으로 만기환급금은 없습니다.'},
        {'title': '보장 제외 및 알릴 의무', 'text': '고의 사고 등 약관에서 정한 사유는 보장에서 제외됩니다. 청약 시 질문에 사실대로 답해야 하며, 중요한 사항을 알리지 않으면 계약 해지 또는 보험금 지급 제한이 생길 수 있습니다.'},
        {'title': '계약 취소·철회 및 해지', 'text': '약관 미전달·중요사항 미설명 등은 계약 취소 사유가 될 수 있습니다. 보험기간 90일 이내 계약은 청약철회 대상에서 제외됩니다. 중도 해지 시 환급금이 납입보험료보다 적거나 없을 수 있습니다.'},
        {'title': '기타 안내', 'text': '장애인전환특약, 예금자보호, 위법계약 해지권 등의 자세한 적용 조건은 보험사 공식 안내와 약관을 확인해주세요. 보험 상담은 하나손해보험 1566-3000에서 받을 수 있습니다.'},
    ],
}
