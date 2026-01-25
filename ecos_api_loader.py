import requests
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# 한글 폰트 설정 (Windows)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# API 키 설정
API_KEY = "8M582RJODBNLJSVY062D"
BASE_URL = "https://ecos.bok.or.kr/api"

# 조회할 통계코드 리스트
stat_codes = {
    "902Y014": {"name": "외환보유액", "cycle": "M", "category": "외환"},
    "902Y015": {"name": "경제성장률", "cycle": "Q", "category": "성장"},
    "902Y016": {"name": "명목GDP", "cycle": "A", "category": "GDP"},
    "902Y018": {"name": "1인당GDP", "cycle": "A", "category": "GDP"},
    "902Y012": {"name": "수출", "cycle": "M", "category": "무역"},
    "902Y013": {"name": "수입", "cycle": "M", "category": "무역"},
}

# 조회 기간 설정
start_date = "202001"
end_date = datetime.now().strftime("%Y%m")

# 표시할 국가 (한국, 미국, 일본, 중국)
target_countries = ['한국', '미국', '일본', '중국']

print(f"조회 기간: {start_date} ~ {end_date}")
print(f"대상 국가: {', '.join(target_countries)}\n")
print("="*50)

# 데이터 조회
results = {}

for stat_code, info in stat_codes.items():
    print(f"조회 중: {stat_code} - {info['name']} (주기: {info['cycle']})")
    
    cycle = info['cycle']
    url = f"{BASE_URL}/StatisticSearch/{API_KEY}/json/kr/1/10000/{stat_code}/{cycle}/{start_date}/{end_date}/?/?/?"

    if cycle == 'A':
        s_date = start_date[:4]  # 202001 -> 2020
        e_date = end_date[:4]
    elif cycle == 'Q':
        s_date = f"{start_date[:4]}Q1"  # 202001 -> 2020Q1
        
        # 현재 월을 기준으로 분기 계산 (1~3월: Q1, 4~6월: Q2 ...)
        month = int(end_date[4:])
        quarter = (month - 1) // 3 + 1
        e_date = f"{end_date[:4]}Q{quarter}"
    else:  # 월간(M)인 경우
        s_date = start_date
        e_date = end_date

    # 수정된 s_date, e_date를 URL에 적용
    url = f"{BASE_URL}/StatisticSearch/{API_KEY}/json/kr/1/10000/{stat_code}/{cycle}/{s_date}/{e_date}/?/?/?"
    
    # ... 이하 동일
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        
        if 'RESULT' in data:
            print(f"  ✗ Error: {data['RESULT']['MESSAGE']}\n")
            continue
        
        if 'StatisticSearch' in data and 'row' in data['StatisticSearch']:
            df = pd.DataFrame(data['StatisticSearch']['row'])
            
            # 특정 국가만 필터링
            if 'ITEM_NAME1' in df.columns:
                df = df[df['ITEM_NAME1'].isin(target_countries)]
            
            if not df.empty:
                results[stat_code] = df
                countries = df['ITEM_NAME1'].unique() if 'ITEM_NAME1' in df.columns else []
                print(f"  ✓ {len(df)} 건 조회 완료 ({', '.join(countries)})\n")
            else:
                print(f"  ✗ 필터링 후 데이터 없음\n")
        else:
            print(f"  ✗ 데이터 없음\n")
            
    except requests.exceptions.RequestException as e:
        print(f"  ✗ API 요청 실패 - {e}\n")

# CSV 저장
print("\n" + "="*50)
print("CSV 저장")
print("="*50 + "\n")

for stat_code, df in results.items():
    info = stat_codes[stat_code]
    filename = f"ecos_{stat_code}_{info['name']}_{start_date}_{end_date}.csv"
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    print(f"✓ {filename}")

# ========== 시각화 ==========
print("\n" + "="*50)
print("데이터 시각화")
print("="*50 + "\n")

# 국가별 색상
country_colors = {
    '한국': '#d62728',  # 빨강
    '미국': '#1f77b4',  # 파랑
    '일본': '#ff7f0e',  # 주황
    '중국': '#2ca02c',  # 초록
}

# 1. 외환보유액
if "902Y014" in results:
    plt.figure(figsize=(14, 7))
    df = results["902Y014"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        plt.plot(df_c['TIME'], df_c['DATA_VALUE'], 
                marker='o', markersize=3, linewidth=2.5,
                color=country_colors.get(country, 'gray'), label=country)
    
    plt.title('외환보유액 추이', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('기간', fontsize=12)
    plt.ylabel('백만 달러', fontsize=12)
    plt.legend(loc='best', fontsize=11)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.tight_layout()
    plt.savefig('1_외환보유액.png', dpi=300, bbox_inches='tight')
    print("✓ 1_외환보유액.png")

# 2. 무역 규모 (수출 + 수입)
if "902Y012" in results and "902Y013" in results:
    fig, axes = plt.subplots(1, 2, figsize=(18, 6))
    
    # 수출
    df = results["902Y012"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        axes[0].plot(df_c['TIME'], df_c['DATA_VALUE'], 
                    marker='o', markersize=3, linewidth=2.5,
                    color=country_colors.get(country, 'gray'), label=country)
    
    axes[0].set_title('수출 추이', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('기간', fontsize=11)
    axes[0].set_ylabel('백만 달러', fontsize=11)
    axes[0].legend(loc='best', fontsize=10)
    axes[0].grid(True, alpha=0.3, linestyle='--')
    axes[0].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    
    # 수입
    df = results["902Y013"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        axes[1].plot(df_c['TIME'], df_c['DATA_VALUE'], 
                    marker='o', markersize=3, linewidth=2.5,
                    color=country_colors.get(country, 'gray'), label=country)
    
    axes[1].set_title('수입 추이', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('기간', fontsize=11)
    axes[1].set_ylabel('백만 달러', fontsize=11)
    axes[1].legend(loc='best', fontsize=10)
    axes[1].grid(True, alpha=0.3, linestyle='--')
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    
    plt.suptitle('무역 규모 (수출/수입)', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig('2_무역규모.png', dpi=300, bbox_inches='tight')
    print("✓ 2_무역규모.png")

# 3. 1인당 GDP
if "902Y018" in results:
    fig, axes = plt.subplots(1, 2, figsize=(18, 6))
    
    df = results["902Y018"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    # 라인 차트
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        axes[0].plot(df_c['TIME'], df_c['DATA_VALUE'], 
                    marker='o', markersize=5, linewidth=2.5,
                    color=country_colors.get(country, 'gray'), label=country)
    
    axes[0].set_title('1인당 GDP 추이', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('연도', fontsize=11)
    axes[0].set_ylabel('달러', fontsize=11)
    axes[0].legend(loc='best', fontsize=10)
    axes[0].grid(True, alpha=0.3, linestyle='--')
    axes[0].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    
    # 최신 연도 바 차트
    latest_year = df['TIME'].max()
    df_latest = df[df['TIME'] == latest_year].sort_values('DATA_VALUE', ascending=True)
    
    countries = df_latest['ITEM_NAME1'].tolist()
    values = df_latest['DATA_VALUE'].tolist()
    bar_colors = [country_colors.get(c, 'gray') for c in countries]
    
    bars = axes[1].barh(countries, values, color=bar_colors)
    for i, (bar, value) in enumerate(zip(bars, values)):
        axes[1].text(value + max(values)*0.01, i, f'${value:,.0f}', 
                    va='center', fontsize=11, fontweight='bold')
    
    axes[1].set_title(f'1인당 GDP 비교 ({latest_year.year}년)', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('달러', fontsize=11)
    axes[1].grid(True, alpha=0.3, axis='x', linestyle='--')
    
    plt.suptitle('1인당 GDP', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig('3_1인당GDP.png', dpi=300, bbox_inches='tight')
    print("✓ 3_1인당GDP.png")

# 4. 명목 GDP 비교
if "902Y016" in results:
    fig, axes = plt.subplots(1, 2, figsize=(18, 6))
    
    df = results["902Y016"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    # 라인 차트
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        axes[0].plot(df_c['TIME'], df_c['DATA_VALUE'], 
                    marker='o', markersize=5, linewidth=2.5,
                    color=country_colors.get(country, 'gray'), label=country)
    
    axes[0].set_title('명목 GDP 추이', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('연도', fontsize=11)
    axes[0].set_ylabel('10억 달러', fontsize=11)
    axes[0].legend(loc='best', fontsize=10)
    axes[0].grid(True, alpha=0.3, linestyle='--')
    axes[0].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    
    # 최신 연도 바 차트
    latest_year = df['TIME'].max()
    df_latest = df[df['TIME'] == latest_year].sort_values('DATA_VALUE', ascending=True)
    
    countries = df_latest['ITEM_NAME1'].tolist()
    values = df_latest['DATA_VALUE'].tolist()
    bar_colors = [country_colors.get(c, 'gray') for c in countries]
    
    bars = axes[1].barh(countries, values, color=bar_colors)
    for i, (bar, value) in enumerate(zip(bars, values)):
        axes[1].text(value + max(values)*0.01, i, f'${value:,.0f}B', 
                    va='center', fontsize=11, fontweight='bold')
    
    axes[1].set_title(f'명목 GDP 비교 ({latest_year.year}년)', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('10억 달러', fontsize=11)
    axes[1].grid(True, alpha=0.3, axis='x', linestyle='--')
    
    plt.suptitle('명목 GDP', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig('4_명목GDP.png', dpi=300, bbox_inches='tight')
    print("✓ 4_명목GDP.png")

# 5. 경제성장률
if "902Y015" in results:
    plt.figure(figsize=(14, 7))
    
    df = results["902Y015"].copy()
    if df['TIME'].str.len().iloc[0] == 6:
        df['TIME'] = pd.PeriodIndex(df['TIME'], freq='Q').to_timestamp()
    else:
        df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        plt.plot(df_c['TIME'], df_c['DATA_VALUE'], 
                marker='o', markersize=4, linewidth=2.5,
                color=country_colors.get(country, 'gray'), label=country)
    
    plt.axhline(y=0, color='black', linestyle='-', linewidth=0.8, alpha=0.5)
    plt.title('경제성장률 추이', fontsize=16, fontweight='bold', pad=20)
    plt.xlabel('기간', fontsize=12)
    plt.ylabel('성장률 (%)', fontsize=12)
    plt.legend(loc='best', fontsize=11)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.tight_layout()
    plt.savefig('5_경제성장률.png', dpi=300, bbox_inches='tight')
    print("✓ 5_경제성장률.png")

# 6. 종합 대시보드
fig = plt.figure(figsize=(20, 14))
gs = fig.add_gridspec(3, 2, hspace=0.35, wspace=0.3)

# (1) 명목 GDP
if "902Y016" in results:
    ax = fig.add_subplot(gs[0, 0])
    df = results["902Y016"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        ax.plot(df_c['TIME'], df_c['DATA_VALUE'], marker='o', markersize=4, linewidth=2,
                color=country_colors.get(country, 'gray'), label=country)
    
    ax.set_title('명목 GDP', fontsize=12, fontweight='bold')
    ax.set_ylabel('10억 달러', fontsize=10)
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

# (2) 1인당 GDP
if "902Y018" in results:
    ax = fig.add_subplot(gs[0, 1])
    df = results["902Y018"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        ax.plot(df_c['TIME'], df_c['DATA_VALUE'], marker='o', markersize=4, linewidth=2,
                color=country_colors.get(country, 'gray'), label=country)
    
    ax.set_title('1인당 GDP', fontsize=12, fontweight='bold')
    ax.set_ylabel('달러', fontsize=10)
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

# (3) 경제성장률
if "902Y015" in results:
    ax = fig.add_subplot(gs[1, 0])
    df = results["902Y015"].copy()
    if df['TIME'].str.len().iloc[0] == 6:
        df['TIME'] = pd.PeriodIndex(df['TIME'], freq='Q').to_timestamp()
    else:
        df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        ax.plot(df_c['TIME'], df_c['DATA_VALUE'], marker='o', markersize=3, linewidth=2,
                color=country_colors.get(country, 'gray'), label=country)
    
    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8, alpha=0.5)
    ax.set_title('경제성장률', fontsize=12, fontweight='bold')
    ax.set_ylabel('%', fontsize=10)
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

# (4) 외환보유액
if "902Y014" in results:
    ax = fig.add_subplot(gs[1, 1])
    df = results["902Y014"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        ax.plot(df_c['TIME'], df_c['DATA_VALUE'], marker='o', markersize=3, linewidth=2,
                color=country_colors.get(country, 'gray'), label=country)
    
    ax.set_title('외환보유액', fontsize=12, fontweight='bold')
    ax.set_ylabel('백만 달러', fontsize=10)
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

# (5) 수출
if "902Y012" in results:
    ax = fig.add_subplot(gs[2, 0])
    df = results["902Y012"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        ax.plot(df_c['TIME'], df_c['DATA_VALUE'], marker='o', markersize=3, linewidth=2,
                color=country_colors.get(country, 'gray'), label=country)
    
    ax.set_title('수출', fontsize=12, fontweight='bold')
    ax.set_ylabel('백만 달러', fontsize=10)
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

# (6) 수입
if "902Y013" in results:
    ax = fig.add_subplot(gs[2, 1])
    df = results["902Y013"].copy()
    df['TIME'] = pd.to_datetime(df['TIME'], format='%Y%m')
    df['DATA_VALUE'] = pd.to_numeric(df['DATA_VALUE'], errors='coerce')
    df = df.dropna(subset=['DATA_VALUE']).sort_values('TIME')
    
    for country in df['ITEM_NAME1'].unique():
        df_c = df[df['ITEM_NAME1'] == country]
        ax.plot(df_c['TIME'], df_c['DATA_VALUE'], marker='o', markersize=3, linewidth=2,
                color=country_colors.get(country, 'gray'), label=country)
    
    ax.set_title('수입', fontsize=12, fontweight='bold')
    ax.set_ylabel('백만 달러', fontsize=10)
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

plt.suptitle('주요국 경제지표 종합 대시보드 (한국, 미국, 일본, 중국)', 
             fontsize=18, fontweight='bold', y=0.995)
plt.savefig('6_종합대시보드.png', dpi=300, bbox_inches='tight')
print("✓ 6_종합대시보드.png")

plt.show()
print("\n✅ 모든 차트가 생성되었습니다!")