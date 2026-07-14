import streamlit as st
import datetime
from dateutil.relativedelta import relativedelta

# 1. 페이지 기본 설정 및 디자인
st.set_page_config(page_title="버스공제회 대인 합의금 산출기", layout="wide")
st.markdown("""
    <style>
    .main-title {font-size: 30px; font-weight: bold; color: #1E3A8A; margin-bottom: 20px;}
    .sub-title {font-size: 18px; font-weight: bold; color: #2563EB; border-bottom: 2px solid #2563EB; padding-bottom: 5px; margin-top: 15px;}
    .result-box {background-color: #F3F4F6; padding: 20px; border-radius: 10px; border-left: 5px solid #1E3A8A;}
    .total-price {font-size: 24px; font-weight: bold; color: #DC2626;}
    </style>
""", unsafe_allow_html=True)

st.write('<div class="main-title">🚌 대인 보상금 산출 시스템 (v2.0 Web)</div>', unsafe_allow_html=True)

# 2. 화면 분할 (좌측: 입력창 / 우측: 결과 리포트)
col_input, col_result = st.columns([1, 1.2])

# --- [좌측: 직접 입력 영역] ---
with col_input:
    st.write('<div class="sub-title">1. 피해자 및 사고 기본 정보</div>', unsafe_allow_html=True)
    name = st.text_input("피해자명", value="홍길동")
    birth = st.date_input("생년월일", value=datetime.date(1980, 1, 1))
    accident_date = st.date_input("사고일시", value=datetime.date(2026, 1, 1))
    accident_desc = st.text_area("사고 내용", value="상기일시 장소에서 자차량의 급정거로 인해 발생한 차내 전도 사고임")
    
    st.write('<div class="sub-title">2. 장해율 및 과실/기여도 판단</div>', unsafe_allow_html=True)
    fault = st.number_input("과실 비율 (%)", min_value=0, max_value=100, value=20) / 100
    contribution = st.number_input("장해 기여도 (%)", min_value=0, max_value=100, value=100) / 100
    
    # [수정/추가된 부분] 장해율 직접 입력 칸 (A, B)
    col_dis1, col_dis2 = st.columns(2)
    with col_dis1:
        disability_A = st.number_input("장해율 A (%)", min_value=0.0, max_value=100.0, value=14.0, step=0.1) / 100
    with col_dis2:
        disability_B = st.number_input("장해율 B (%) (복합 장해 아닐 시 0)", min_value=0.0, max_value=100.0, value=0.0, step=0.1) / 100

    injury_grade = st.selectbox("부상급수", ["01급", "02급", "03급", "04급", "05급", "06급", "07급", "08급", "09급", "10급", "11급", "12급", "13급", "14급"], index=4)
    disability_type = st.radio("장해 구분", ["영구장해", "한시장해"], index=1)
    
    if disability_type == "한시장해":
        disability_years = st.selectbox("한시 기간", ["1년", "2년", "3년", "4년", "5년", "7년", "10년"], index=4)
    else:
        disability_years = "영구"
        
    diag_date = st.date_input("장해진단일자", value=datetime.date(2026, 7, 1))
    
    st.write('<div class="sub-title">3. 입원/통원 및 기타 비용</div>', unsafe_allow_html=True)
    inpatient_start = st.date_input("입원일자", value=datetime.date(2026, 1, 1))
    inpatient_end = st.date_input("퇴원일자", value=datetime.date(2026, 1, 18))
    outpatient_days = st.number_input("통원일수", min_value=0, value=50)
    
    future_med_cost = st.number_input("향후치료비 (원)", min_value=0, value=0)
    estimated_med_cost = st.number_input("예상치료비 (원)", min_value=0, value=30000000)

# --- [내부 핵심 연산 엔진] ---
# 복합장해율 계산 및 기여도 반영 로직 (엑셀 K18 수식 이식)
# K14 = A * 기여도, L14 = B * 기여도
k14 = disability_A * contribution
l14 = disability_B * contribution
final_disability_rate = round(k14 + ((1 - k14) * l14), 4)

# 만 나이 계산
age = relativedelta(diag_date, birth).years

# 65세 만기 개월수 계산
sixty_five_limit = birth + relativedelta(years=65)
if diag_date < sixty_five_limit:
    months_left = (sixty_five_limit.year - diag_date.year) * 12 + (sixty_five_limit.month - diag_date.month)
else:
    months_left = 0

# 나이별 보장 한도 산출
if age < 62:
    max_months = months_left
elif age < 67:
    max_months = 36
elif age < 76:
    max_months = 24
else:
    max_months = 12

# 최종 인정 개월수 산출
if disability_type == "한시장해":
    years_map = {"1년": 12, "2년": 24, "3년": 36, "4년": 48, "5년": 60, "7년": 84, "10년": 120}
    selected_months = years_map[disability_years]
    applied_months = min(selected_months, max_months)
else:
    applied_months = max_months

# 호프만 계수 계산
hoffman_factor = 0.0
for i in range(1, applied_months + 1):
    hoffman_factor += 1 / (1 + (i * (0.05 / 12)))
hoffman_factor = round(min(240.0, hoffman_factor), 4)

# 가상의 노임 데이터 매칭 (엑셀 동기화)
daily_wage = 93061      
monthly_wage = 3347937   
nursing_wage = 131381    

# 각 항목별 보상금 계산
injury_comfort_money = 1000000  
etc_compensation = 8000 * outpatient_days * (1 - fault) 

inpatient_days = max(0, (inpatient_end - inpatient_start).days)
loss_of_earnings = daily_wage * inpatient_days * (1 - fault) 

# 상실수익액 연산에 새로 계산된 복합 장해율(final_disability_rate)을 정확히 대입
lost_future_earnings = round(monthly_wage * hoffman_factor * final_disability_rate * (1 - fault)) 

# 간병비 계산
nursing_days_limit = 15 if injury_grade == "05급" else 0 
nursing_days = min(inpatient_days, nursing_days_limit)
nursing_cost = nursing_wage * nursing_days

# 치료비 상계액
treatment_offset = (nursing_cost + estimated_med_cost + future_med_cost) * fault

# 최종 합의금 및 절사 계산 (엑셀과 동일한 단수절사 방식)
subtotal = (injury_comfort_money * (1-fault)) + etc_compensation + loss_of_earnings + lost_future_earnings + future_med_cost + nursing_cost + estimated_med_cost - treatment_offset
final_payout = (subtotal // 10000) * 10000 

# --- [우측: 결과 화면 출력] ---
with col_result:
    st.write(f'<div class="sub-title">📊 [{name}]님 대인 보상 산출 결과</div>', unsafe_allow_html=True)
    
    with st.container():
        st.markdown(f"""
        <div class="result-box">
            <p><b>■ 대상자 나이:</b> 만 {age}세 (장해진단일자 기준)</p>
            <p><b>■ 적용된 최종 장해율:</b> <span style="color:#2563EB; font-weight:bold;">{final_disability_rate * 100:.2f}%</span> (기여도 반영 복합 장해율)</p>
            <p><b>■ 장해 적용 개월 수:</b> <span style="color:#2563EB; font-weight:bold;">{applied_months} 개월</span> (호프만계수: {hoffman_factor})</p>
            <hr>
            <table style="width:100%; border-collapse: collapse;">
                <tr style="border-bottom: 1px solid #ddd;"><td style="padding:8px;"><b>1. 위자료 (부상 기준)</b></td><td style="text-align:right;">{int(injury_comfort_money*(1-fault)):,} 원</td></tr>
                <tr style="border-bottom: 1px solid #ddd;"><td style="padding:8px;"><b>2. 기타손배금 (통원 {outpatient_days}일)</b></td><td style="text-align:right;">{int(etc_compensation):,} 원</td></tr>
                <tr style="border-bottom: 1px solid #ddd;"><td style="padding:8px;"><b>3. 휴업손해액 (입원 {inpatient_days}일)</b></td><td style="text-align:right;">{int(loss_of_earnings):,} 원</td></tr>
                <tr style="border-bottom: 1px solid #ddd;"><td style="padding:8px;"><b>4. 상실수익액</b></td><td style="text-align:right;">{int(lost_future_earnings):,} 원</td></tr>
                <tr style="border-bottom: 1px solid #ddd;"><td style="padding:8px;"><b>5. 간병비 ({nursing_days}일 인정)</b></td><td style="text-align:right;">{int(nursing_cost):,} 원</td></tr>
                <tr style="border-bottom: 1px solid #ddd;"><td style="padding:8px;"><b>6. 예상치료비</b></td><td style="text-align:right;">{int(estimated_med_cost):,} 원</td></tr>
                <tr style="border-bottom: 2px solid #2563EB; color:#DC2626;"><td style="padding:8px;"><b>7. 치료비 과실 상계액 (-)</b></td><td style="text-align:right;">-{int(treatment_offset):,} 원</td></tr>
                <tr style="font-size:20px; font-weight:bold; color:#1E3A8A;">
                    <td style="padding:15px 8px 5px 8px;"><b>규정 합의금 총액</b></td>
                    <td style="text-align:right; padding:15px 8px 5px 8px;">{int(subtotal):,} 원</td>
                </tr>
                <tr style="font-size:24px; font-weight:bold; color:#DC2626; background-color:#FEE2E2;">
                    <td style="padding:10px 8px;"><b>★ 최종 합의 금액 (절사후)</b></td>
                    <td style="text-align:right; padding:10px 8px;">{int(final_payout):,} 원</td>
                </tr>
            </table>
        </div>
        """, unsafe_allow_html=True)
    
    st.write("")
    st.button("📄 프린터 출력 / PDF 저장")