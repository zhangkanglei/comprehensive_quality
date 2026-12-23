import io

p = "app/pdf_templates/archive.html"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def blk(t):
    return t.replace("\n", nl)


old = blk('''          grid: { left: 10, right: 20, top: 30, bottom: 10, containLabel: true },
          tooltip: { trigger: 'axis' },
          legend: { data: ['点评次数', '小红花'], right: 0, top: 0, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 9, color: '#64748b' } },
          xAxis: { type: 'category', data: CHARTS.trend.labels, boundaryGap: false, axisLine: { lineStyle: { color: '#e2e8f0' } }, axisLabel: { color: '#94a3b8', fontSize: 9, interval: 'auto', hideOverlap: true, margin: 8 } },
          yAxis: { type: 'value', splitLine: { lineStyle: { color: '#eef2f8' } }, axisLabel: { color: '#94a3b8' } },
          series: [
            { name: '点评次数', type: 'line', smooth: true, symbolSize: 5, data: CHARTS.trend.counts, itemStyle: { color: '#1d4ed8' }, areaStyle: { color: 'rgba(29,78,216,.12)' } },
            { name: '小红花', type: 'line', smooth: true, symbolSize: 5, data: CHARTS.trend.flowers, itemStyle: { color: '#ef4444' } }
          ]''')

new = blk('''          grid: { left: 10, right: 14, top: 34, bottom: 10, containLabel: true },
          tooltip: { trigger: 'axis' },
          legend: { data: ['点评次数', '小红花'], right: 0, top: 0, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 9, color: '#64748b' } },
          xAxis: { type: 'category', data: CHARTS.trend.labels, boundaryGap: false, axisLine: { lineStyle: { color: '#e2e8f0' } }, axisLabel: { color: '#94a3b8', fontSize: 9, interval: 'auto', hideOverlap: true, margin: 8 } },
          yAxis: [
            { type: 'value', name: '次数', nameTextStyle: { color: '#94a3b8', fontSize: 9 }, minInterval: 1, splitLine: { lineStyle: { color: '#eef2f8' } }, axisLabel: { color: '#94a3b8', fontSize: 9 } },
            { type: 'value', name: '红花', nameTextStyle: { color: '#94a3b8', fontSize: 9 }, minInterval: 1, splitLine: { show: false }, axisLabel: { color: '#f87171', fontSize: 9 } }
          ],
          series: [
            { name: '点评次数', type: 'line', yAxisIndex: 0, smooth: true, symbolSize: 5, data: CHARTS.trend.counts, itemStyle: { color: '#1d4ed8' }, areaStyle: { color: 'rgba(29,78,216,.12)' } },
            { name: '小红花', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 5, data: CHARTS.trend.flowers, itemStyle: { color: '#ef4444' }, lineStyle: { width: 1.6 } }
          ]''')

assert old in s, "trend option block not found"
s = s.replace(old, new, 1)

# 雷达图放大一些，减少留白
s = s.replace("            radius: '62%',", "            radius: '68%',", 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
