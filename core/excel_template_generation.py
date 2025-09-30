import copy
import pandas as pd
import numpy as np
import xlsxwriter
import datetime
from core.utils import get_cv, cv_type, get_trend


"""
2.规则泛化分析结果输出相关函数
"""

# 2.1 excel格式设置
biaotou = '#44546A'
title = '#44546A'
title_sub1 = '#00868B'
title_sub2 = '#00E5EE'
text = '#F2F2F2'
xunhuan1 = '#D1D1D1'
xunhuan2 = '#E3E3E3'
title_size = 12
text_title_size = 9
text_size = 8
split_color = 'white'

# 条件格式: 蓝色数据条，不指定最大、最小值，绿色
condition_format_green_no = {'type': 'data_bar', 'bar_solid': True, 'data_bar_2010': True,
                             'bar_color': '#65d97d'}
# 条件格式: 黄色数据条，不指定最大、最小值，橙色
condition_format_red_no = {'type': 'data_bar', 'bar_solid': True, 'data_bar_2010': True,
                           'bar_color': '#f2572d'}
# 条件格式: 黄色数据条，不指定最大、最小值，橙色
condition_format_pink_no = {'type': 'data_bar', 'bar_solid': True, 'data_bar_2010': True,
                            'bar_color': '#FF69B4'}
condition_format_blue_no = {'type': 'data_bar', 'bar_solid': True, 'data_bar_2010': True,
                            'bar_color': '#1E90FF'}
condition_format_3_color = {'type': '3_color_scale',
                            'max_color': '#F8696B', 'mid_color': '#FFEB84', 'min_color': '#63BE7B'}

#  总标题
title_dic = {'bold': True, 'font_name': 'Arial', 'font_size': title_size, 'font_color': 'white',
             'top_color': biaotou, 'bottom_color': biaotou, 'left_color': biaotou,
             'right_color': biaotou, 'bg_color': biaotou}

# 表格正文: 边框白色，字体12，背景深灰色、居中
subtitle_format = {'border': True, 'font_size': text_title_size, 'font_name': 'Arial', 'font_color': 'white',
                   'left_color': 'white', 'right_color': 'white', 'bg_color': biaotou,
                   'align': 'center', 'valign': 'vcenter'}

# 表格正文: 边框白色，字体12，背景灰色1、居中
body_text_format_01 = {'border': True, 'font_size': text_size, 'font_name': 'Arial',
                       'bg_color': text, 'top_color': split_color,
                       'bottom_color': split_color,
                       'left_color': split_color,
                       'right_color': split_color,
                       'align': 'center', 'valign': 'vcenter'}

# 正文左对齐
body_text_left_format_01 = copy.deepcopy(body_text_format_01)
body_text_left_format_01['align'] = 'left'
# 正文为比率
body_text_per_format_01 = copy.deepcopy(body_text_format_01)
body_text_per_format_01['num_format'] = '0.00%'

# 表格正文: 边框白色，字体12，背景灰色2、居中
body_text_format_02 = {'border': True, 'font_size': text_size, 'font_name': 'Arial',
                       'bg_color': xunhuan2, 'top_color': split_color,
                       'bottom_color': split_color,
                       'left_color': split_color,
                       'right_color': split_color,
                       'align': 'center', 'valign': 'vcenter'}

# 正文左对齐
body_text_left_format_02 = copy.deepcopy(body_text_format_02)
body_text_left_format_02['align'] = 'left'
# 正文为比率
body_text_per_format_02 = copy.deepcopy(body_text_format_02)
body_text_per_format_02['num_format'] = '0.00%'

# 2.2 规则稳定性说明

type_dic = pd.DataFrame(
    [[1, '0%~15%', '非常稳定'], [2, '15%~40%', '相对稳定'], [3, '40%~75%', '不稳定'], [4, '>75%', '极不稳定']])


# 2.3自动获取单元格内容的length，如果包含汉字，则一个汉字计数为2，如果是英文，则计数为1
def get_same_len(x):
    """
    :param x:       输入内容
    :return:        字符串长度
    """
    import re
    if type(x) != str:
        x = str(x)
    l = list(x)
    num = 0
    for i in l:
        if re.match("[\u4e00-\u9fa5]+", i):
            num = num + 2
        else:
            num = num + 1
    return num


# 2.4 自动获取每一列的最大长度
def get_max_len(data, nrows, ncols, max_len=60):
    """
    自动计算每一列的长度
    （1）先获得每一列的最长的一个单元格内容的长度
    （2）如果超过最大长度限制，则只取最大程度，其余内容自动换行，否则无需限制
    字符串length对应到excel的单元格列宽需要缩小到0.73684，具体缩放比例可以修改
    """
    data = data.fillna('')
    res = []
    res1 = []
    column = data.columns
    for i in range(len(column)):
        x = column[[i]][0]
        res1.append(get_same_len(x))
    res2 = []
    for i in range(ncols):
        tmp = []
        for j in range(nrows):
            tmp.append(get_same_len(data.iloc[j, i]))
        tmp = max(tmp)
        if tmp > max_len:
            tmp = max_len
        res2.append(tmp * 0.73684)
    for i, j in zip(res1, res2):
        res.append(max(i, j))
    return res


# 2.5 规则泛化说明函数
def description_output(wb, sheet_name, df1, df2, offset, base_lift):
    """
    :param wb:              excel 文件
    :param sheet_name:       sheet_name
    :param df1:            待输出数据框1
    :param df2:            待输出数据框2
    :param offset:          输出位置
    :param base_lift:       最小lift
    :return:        策略泛化结果说明
    """
    nrows, ncols = df1.shape
    first_title = wb.add_format(title_dic)
    body_text_title = wb.add_format(subtitle_format)
    body_text_center = wb.add_format(body_text_format_01)
    body_text_left = wb.add_format(body_text_left_format_01)
    body_text_percent = wb.add_format(body_text_per_format_01)
    body_text_format_01_01 = copy.deepcopy(body_text_format_01)
    body_text_format_01_01['text_wrap'] = 1
    body_text_center_01 = wb.add_format(body_text_format_01_01)
    column = df1.columns
    ws = wb.add_worksheet(sheet_name)
    ws.hide_gridlines({'option': 1})
    ws.set_column(0, 0, 2)
    for i in range(len(column)):
        x = column[[i]][0]
        ll = get_same_len(x)
        lll = max(8, ll)
        ws.set_column(i + offset, i + offset, lll)
    ws.merge_range(offset, offset, offset, ncols, '1.规则说明', first_title)
    ws.set_row(2, 7)
    title_01 = ['规则类型', '规则上线标准']
    ws.write(3, 1, title_01[0], body_text_title)
    ws.merge_range(3, 2, 3, 5, title_01[1], body_text_title)
    rule_type01 = 'HC'
    rule_type02 = 'FR/CR'
    text_01 = '准入类规则需结合产品和适用场景进行考虑'
    text_021 = "同时满足如下条件："
    text_022 = "1.近n个月额外触碰Lift>=" + str(base_lift) + "的月份占比>=80%"
    text_023 = "2.按月统计的额外触碰率离散度稳定（非常稳定或相对稳定）"
    text_024 = "注：追踪月份至少 >= 3"
    ws.write(4, 1, rule_type01, body_text_center)
    ws.merge_range(4, 2, 4, 5, text_01, body_text_left)
    ws.merge_range(5, 1, 8, 1, rule_type02, body_text_center)
    ws.merge_range(5, 2, 5, 5, text_021, body_text_left)
    ws.merge_range(6, 2, 6, 5, text_022, body_text_left)
    ws.merge_range(7, 2, 7, 5, text_023, body_text_left)
    ws.merge_range(8, 2, 8, 5, text_024, body_text_left)
    ws.set_row(9, 7)
    # 增加备注
    title = ['序号', '波动幅度', '类型', '备注']
    for i in range(len(title) - 1):
        ws.write(10, i + 1, title[i], body_text_title)
    ws.merge_range(10, len(title), 10, len(title) + 1, '备注', body_text_title)
    rshape, cshape = type_dic.shape
    for i in range(rshape):
        for j in range(cshape):
            ws.write(10 + 1 + i, j + 1, type_dic.iloc[i][j], body_text_center)
    ws.merge_range(10 + 1, cshape + 1, 10 + rshape, cshape + 2, '波动幅度=离散度', body_text_center)
    ws.set_row(15, 7)
    ws.merge_range(16, 1, 16, ncols, '2.规则逻辑', first_title)
    ws.set_row(17, 7)
    df1 = df1.replace(np.nan, '')
    df1 = df1.replace(np.inf, 'Inf')
    for i in range(len(column)):
        x = column[[i]][0]
        ll = get_same_len(x)
        lll = max(8, ll)
        ws.set_column(i + 1, i + 1, lll)
    for j in range(ncols):
        ws.write(18, j + 1, column[j], body_text_title)
    for i in range(nrows):
        for j in range(ncols):
            if 'odds' in column[j] or 'Odds' in column[j]:
                ws.conditional_format(19, j + 1, 19 + nrows - 1, j + 1, condition_format_pink_no)
            value = df1.iloc[i][j]
            if '%' in column[j] or 'Rate' in column[j] or '占比' in column[j] or '率' in column[j]:
                ws.write(19 + i, j + 1, value, body_text_percent)
            else:
                ws.write(19 + i, j + 1, value, body_text_center)
    ws.set_row(19 + nrows, 7)
    ws.merge_range(19 + nrows + 1, 1, 19 + nrows + 1, ncols, '3.规则字段', first_title)
    ws.set_row(19 + nrows + 2, 7)
    nrows2, ncols2 = df2.shape
    df2 = df2.replace(np.nan, '')
    df2 = df2.replace(np.inf, 'Inf')
    column = df2.columns
    need_len = get_max_len(data=df2.iloc[:, 1:], nrows=nrows2, ncols=ncols2 - 1, max_len=45)
    for i in range(len(need_len)):
        ws.set_column(i + 2, i + 2, need_len[i])
    for j in range(ncols2):
        ws.write(19 + nrows + 3, j + 1, column[j], body_text_title)
    for i in range(nrows2):
        for j in range(ncols2):
            value = df2.iloc[i][j]
            ws.write(19 + nrows + 4 + i, j + 1, value, body_text_center_01)


# 2.6 规则泛化指标说明
word_desc = [{'评估内容': '样本类型', '内容详细含义': '测算和泛化样本细分类型', '备注': '取值可以是地域、渠道等'},
             {'评估内容': '风险类型',
              '内容详细含义': '测算和泛化变量为欺诈类变量则属于短期风险；测算和泛化变量为信用变量则属于中长期风险',
              '备注': None},
             {'评估内容': '目标字段', '内容详细含义': '测算和泛化的目标字段', '备注': None},
             {'评估内容': '规则类型', '内容详细含义': 'FR/CR/HC', '备注': 'FR是欺诈类规则；CR为信用类规则；HC为强规则'},
             {'评估内容': '申请量', '内容详细含义': '申请量', '备注': None},
             {'评估内容': '通过量', '内容详细含义': '审批通过量', '备注': None},
             {'评估内容': '通过率', '内容详细含义': '通过量/申请量', '备注': None},
             {'评估内容': '用信量', '内容详细含义': '审批通过且支用量', '备注': None},
             {'评估内容': '用信率', '内容详细含义': '用信量/通过量', '备注': None},
             {'评估内容': '置前触碰量', '内容详细含义': '已有所有规则触碰量', '备注': None},
             {'评估内容': '策略触碰量', '内容详细含义': '待上线规则触碰量（包含申请拒绝触碰和申请通过触碰）',
              '备注': None},
             {'评估内容': '重复触碰量', '内容详细含义': '待上线规则和已有规则重复触碰量', '备注': None},
             {'评估内容': '额外触碰量', '内容详细含义': '待上线规则在申请通过样本上触碰量', '备注': None},
             {'评估内容': '置后触碰量', '内容详细含义': '已有所有规则和待上线规则一共触碰量', '备注': None},
             {'评估内容': '置前触碰率', '内容详细含义': '置前触碰量/申请量', '备注': None},
             {'评估内容': '策略触碰率', '内容详细含义': '策略触碰量/申请量', '备注': None},
             {'评估内容': '重复触碰率', '内容详细含义': '重复触碰量/申请量', '备注': None},
             {'评估内容': '额外触碰率', '内容详细含义': '额外触碰量/申请量', '备注': None},
             {'评估内容': '置后触碰率', '内容详细含义': '置后触碰量/申请量', '备注': None},
             {'评估内容': '重复触碰占策略触碰比例', '内容详细含义': '重复触碰量）/策略触碰量', '备注': None},
             {'评估内容': '额外触碰占策略触碰比例', '内容详细含义': '额外触碰量）/策略触碰量', '备注': None},
             {'评估内容': '整体成熟量', '内容详细含义': '观测成熟量', '备注': None},
             {'评估内容': '额外触碰成熟量', '内容详细含义': '观测成熟且额外触碰量', '备注': None},
             {'评估内容': '整体成熟坏样本量', '内容详细含义': '观测成熟坏样本量', '备注': None},
             {'评估内容': '额外触碰成熟坏样本量', '内容详细含义': '观测成熟且额外触碰坏样本量', '备注': None},
             {'评估内容': 'fpd15整体成熟量', '内容详细含义': 'fpd15观测成熟量', '备注': None},
             {'评估内容': 'fpd15额外触碰成熟量', '内容详细含义': 'fpd15观测成熟且额外触碰量', '备注': None},
             {'评估内容': 'fpd15整体成熟坏样本量', '内容详细含义': 'fpd15观测成熟坏样本量', '备注': None},
             {'评估内容': 'fpd15额外触碰成熟坏样本量', '内容详细含义': 'fpd15观测成熟且额外触碰坏样本量', '备注': None},
             {'评估内容': '整体逾期率', '内容详细含义': '观测成熟样本中逾期样本占比', '备注': None},
             {'评估内容': '额外触碰逾期率', '内容详细含义': '观测成熟且额外触碰样本中逾期样本占比', '备注': None},
             {'评估内容': '额外触碰后整体逾期率', '内容详细含义': '观测成熟样本中剔除额外触碰样本后逾期样本占比',
              '备注': None},
             {'评估内容': '逾期率下降值', '内容详细含义': '策略上线后逾期率下降值', '备注': None},
             {'评估内容': '逾期率下降幅度', '内容详细含义': '策略上线后逾期率下降幅度', '备注': None},
             {'评估内容': '额外触碰Odds', '内容详细含义': '（额外触碰成熟申请单中坏好比）/（非额外触碰成熟申请单坏/好）',
              '备注': None},
             {'评估内容': '额外触碰Lift', '内容详细含义': '（额外触碰成熟申请单中坏样本占比）/（全量成熟申请单坏样本占比）',
              '备注': None},
             {'评估内容': '额外触碰fpd15_Odds',
              '内容详细含义': '（额外触碰fpd15成熟申请单中坏好比）/（非额外触碰fpd15成熟申请单中坏/好）', '备注': None},
             {'评估内容': '额外触碰fpd15_Lift',
              '内容详细含义': '（额外触碰fpd15成熟申请单中坏样本占比）/（全量fpd15成熟申请单坏样本占比）', '备注': None},
             {'评估内容': '额外触碰Lift大于目标值的月份占比',
              '内容详细含义': '额外触碰非空Lift大于阈值月份数/额外触碰非空Lift月份数',
              '备注': '阈值可根据实际情况自己设定，如取值为3'},
             {'评估内容': '置前触碰率离散度', '内容详细含义': '置前触碰率是否稳定',
              '备注': '0%~15%：非常稳定\n15%~40%：相对稳定\n40%~75%：不稳定\n>75%：极不稳定'},
             {'评估内容': '策略触碰率离散度', '内容详细含义': '策略触碰率是否稳定',
              '备注': '0%~15%：非常稳定\n15%~40%：相对稳定\n40%~75%：不稳定\n>75%：极不稳定'},
             {'评估内容': '重复触碰率离散度', '内容详细含义': '重复触碰率是否稳定',
              '备注': '0%~15%：非常稳定\n15%~40%：相对稳定\n40%~75%：不稳定\n>75%：极不稳定'},
             {'评估内容': '额外触碰率离散度', '内容详细含义': '额外触碰率是否稳定',
              '备注': '0%~15%：非常稳定\n15%~40%：相对稳定\n40%~75%：不稳定\n>75%：极不稳定'},
             {'评估内容': '置后触碰率离散度', '内容详细含义': '置后触碰率是否稳定',
              '备注': '0%~15%：非常稳定\n15%~40%：相对稳定\n40%~75%：不稳定\n>75%：极不稳定'},
             {'评估内容': '评估结论', '内容详细含义': '基于策略筛选规则，评估策略是否进行上线', '备注': None}]

word_desc = pd.DataFrame(word_desc)[['评估内容', '内容详细含义', '备注']]


# 2.7 月、周、日泛化结果输出函数
def std_result_output(wb, sheet_name, data, text, offset):
    """
    :param wb:              excel 文件
    :param sheet_name:       sheet_name
    :param data:            数据框
    :param text:            泛化说明
    :param offset:          输出位置
    :return:        按照设定的格式输出策略泛化结果
    """
    nrows, ncols = data.shape
    first_title = wb.add_format(title_dic)
    # 表格正文
    body_text_title = wb.add_format(subtitle_format)
    body_text_center = wb.add_format(body_text_format_01)
    body_text_percent = wb.add_format(body_text_per_format_01)
    body_text_center2 = wb.add_format(body_text_format_02)
    body_text_left2 = wb.add_format(body_text_left_format_02)
    body_text_percent2 = wb.add_format(body_text_per_format_02)
    ws = wb.add_worksheet(sheet_name)
    ws.freeze_panes(6, 11)  # 冻结单元格
    ws.autofilter(offset + 4, offset, offset + 4 + nrows, ncols)
    ws.hide_gridlines({'option': 1})
    ws.set_column(0, 0, 2)
    column = data.columns
    need_len = get_max_len(data=data, nrows=nrows, ncols=ncols, max_len=40)
    for i in range(len(need_len)):
        ws.set_column(i + 1, i + 1, need_len[i])
    ws.merge_range(offset, offset, offset, ncols, sheet_name, first_title)
    ws.set_row(offset + 1, 7)
    ws.merge_range(offset + 1, offset, offset + 1, ncols, '', body_text_left2)
    ws.merge_range(offset + 2, offset, offset + 2, ncols, text, body_text_left2)
    ws.merge_range(offset + 3, offset, offset + 3, ncols, '', body_text_left2)
    ws.set_row(offset + 3, 7)
    data = data.replace(np.nan, '')
    data = data.replace(np.inf, 'Inf')
    for j in range(ncols):
        ws.write(offset + 4, j + 1, column[j], body_text_title)
    for i in range(nrows):
        for j in range(ncols):
            if '量' in column[j]:
                ws.conditional_format(offset + 5, j + 1, offset + 5 + nrows - 1, j + 1, condition_format_green_no)
            elif ('率' in column[j]) or ('占比' in column[j]):
                ws.conditional_format(offset + 5, j + 1, offset + 5 + nrows - 1, j + 1, condition_format_pink_no)
            elif 'odds' in column[j] or 'Odds' in column[j] or 'Lift' in column[j]:
                ws.conditional_format(offset + 5, j + 1, offset + 5 + nrows - 1, j + 1, condition_format_red_no)
            elif '%' in column[j] or '比例' in column[j]:
                ws.conditional_format(offset + 5, j + 1, offset + 5 + nrows - 1, j + 1, condition_format_blue_no)
            value = data.iloc[i][j]
            if int(data.iloc[i, 0] % 2) == 1:
                if '%' in column[j] or 'rate' in column[j] or '占比' in column[j] or '率' in column[j] or '比例' in \
                        column[j]:
                    ws.write(i + offset + 5, j + 1, value, body_text_percent)
                else:
                    ws.write(i + offset + 5, j + 1, value, body_text_center)
            else:
                if '%' in column[j] or 'rate' in column[j] or '占比' in column[j] or '率' in column[j] or '比例' in \
                        column[j]:
                    ws.write(i + offset + 5, j + 1, value, body_text_percent2)
                else:
                    ws.write(i + offset + 5, j + 1, value, body_text_center2)


# 2.8 按月泛化时规则风险表现情况画图函数
def add_combine_plot(wb, ws, column, label_x_start=1 + 6, x_start=1 + 6 + 1, x_end=int(1 + 6 + 1 + 12 * 1 / 2),
                     title='客户级规则效能分析', x_label='申请月',
                     y1_list=None,
                     y2_list=None,
                     x_title='申请月', y1_title='额外触碰Lift', y2_title='规则触碰率', width=760, height=520,
                     if_combine=True, chart1_type='column', chart2_type='line',
                     chart_row=1 + 6 + 12 + 4, chart_col=1):
    """
    :param column: 数据框列名
    :param label_x_start:  数据框列名开始行
    :param x_start:   数据框取值开始行
    :param x_end:    数据框取值结束行
    :param title:    图表名称
    :param x_label:  X轴数据列名
    :param y1_list:  Y1轴数据列名
    :param y2_list:   Y2轴数据列名
    :param x_title:  X轴标题
    :param y1_title:   Y1轴标题
    :param y2_title:    Y2轴标题
    :param width:   图表宽
    :param height:  图表高
    :param if_combine: 是否画组合图，默认是
    :param chart1_type: 组合图1类型，默认是柱状图
    :param chart2_type: 组合图2类型，默认是折线图
    :param chart_row:  图表插入行
    :param chart_col:  图表插入列
    :return:
    """
    if y1_list is None:
        y1_list = ['额外触碰Lift', '额外触碰fpd15_Lift']
    if y2_list is None:
        y2_list = ['置前触碰率', '策略触碰率', '重复触碰率', '额外触碰率', '置后触碰率']
    x1 = list(column).index(x_label) + 1
    y1_index_list = [list(column).index(i) + 1 for i in y1_list]
    y2_index_list = [list(column).index(i) + 1 for i in y2_list]
    column_chart1 = wb.add_chart({'type': chart1_type})
    column_chart1.set_size({'width': width, 'height': height})
    for k in y1_index_list:
        column_chart1.add_series(
            {'name': [ws.name, label_x_start, k],
             'num_font': {'name': '微软雅黑', 'size': 9},
             'categories': [ws.name, x_start, x1, x_end, x1],
             'values': [ws.name, x_start, k, x_end, k],
             'data_labels': {'value': False}
             })
    column_chart1.set_title({'name': title, 'name_font': {'name': '微软雅黑', 'size': 10, 'bold': False}})
    column_chart1.set_x_axis({'name': x_title, 'name_font': {'name': '微软雅黑', 'size': 9, 'bold': False}})
    column_chart1.set_y_axis({'name': y1_title, 'name_font': {'name': '微软雅黑', 'size': 9, 'bold': False}})
    column_chart1.set_chartarea({'border': {'none': True}, 'fill': {'color': text}})
    column_chart1.set_plotarea({'border': {'none': True}, 'fill': {'color': text}})
    if if_combine:
        line_chart2 = wb.add_chart({'type': chart2_type})
        for k in y2_index_list:
            line_chart2.add_series(
                {'name': [ws.name, label_x_start, k],
                 'num_font': {'name': '微软雅黑', 'size': 9},
                 'categories': [ws.name, x_start, x1, x_end, x1],
                 'values': [ws.name, x_start, k, x_end, k],
                 'data_labels': {'value': False},
                 'y2_axis': True
                 })
        column_chart1.combine(line_chart2)
        line_chart2.set_y2_axis({'name': y2_title, 'name_font': {'name': '微软雅黑', 'size': 9, 'bold': False}})
    ws.insert_chart(chart_row, chart_col, column_chart1)


def add_plot(wb, ws, column, label_x_start=1 + 6, x_start=1 + 6 + 1, x_end=int(1 + 6 + 1 + 12 * 1 / 2),
             title='客户级规则效能分析', x_label='申请周',
             y1_list=None, x_title='申请周',
             y1_title='规则触碰率', width=760, height=520, chart1_type='line',
             chart_row=1 + 6 + 12 + 4, chart_col=1):
    """
    插入图形函数
    """
    if y1_list is None:
        y1_list = ['置前触碰率', '策略触碰率', '重复触碰率', '额外触碰率', '置后触碰率']
    x1 = list(column).index(x_label) + 1
    y1_index_list = [list(column).index(i) + 1 for i in y1_list]
    column_chart1 = wb.add_chart({'type': chart1_type})
    column_chart1.set_size({'width': width, 'height': height})
    for k in y1_index_list:
        column_chart1.add_series(
            {'name': [ws.name, label_x_start, k],
             'num_font': {'name': '微软雅黑', 'size': 9},
             'categories': [ws.name, x_start, x1, x_end, x1],
             'values': [ws.name, x_start, k, x_end, k],
             'data_labels': {'value': False}
             })
    column_chart1.set_title({'name': title, 'name_font': {'name': '微软雅黑', 'size': 10, 'bold': False}})
    column_chart1.set_x_axis({'name': x_title, 'name_font': {'name': '微软雅黑', 'size': 9, 'bold': False}})
    column_chart1.set_y_axis({'name': y1_title, 'name_font': {'name': '微软雅黑', 'size': 9, 'bold': False}})
    column_chart1.set_chartarea({'border': {'none': True}, 'fill': {'color': text}})
    column_chart1.set_plotarea({'border': {'none': True}, 'fill': {'color': text}})
    ws.insert_chart(chart_row, chart_col, column_chart1)


# 2.9 规则合并泛化时  按月、周、日输出分析结果函数
def std_result_output_01(wb, sheet_name, data, offset):
    """
    泛化结果输出函数
    """
    nrows, ncols = data.shape
    first_title = wb.add_format(title_dic)
    body_text_title = wb.add_format(subtitle_format)
    body_text_center = wb.add_format(body_text_format_01)
    body_text_left = wb.add_format(body_text_left_format_01)
    body_text_percent = wb.add_format(body_text_per_format_01)
    body_text_center2 = wb.add_format(body_text_format_02)
    body_text_left2 = wb.add_format(body_text_left_format_02)
    body_text_percent2 = wb.add_format(body_text_per_format_02)
    ws = wb.add_worksheet(sheet_name)
    ws.hide_gridlines({'option': 1})
    ws.autofilter(offset + 5, offset, offset + 5 + nrows, ncols)
    ws.set_column(0, 0, 2)
    ws.freeze_panes(7, 10)  ## 冻结单元格
    ws.merge_range(offset, offset, offset, ncols, sheet_name, first_title)
    text1 = None
    text2 = None
    text3 = None
    if '规则泛化' in sheet_name:
        data_01 = data[-3:]
        data_02 = data[data['额外触碰成熟量'] >= 10][-3:]
        data_03 = data[data['整体逾期率'] > 0][-3:]
        hit_rate = sum(data_01['额外触碰量']) / sum(data_01['申请量'])
        risk_double = (data_02['额外触碰成熟坏样本量'].sum() / data_02['额外触碰成熟量'].sum()) / (
                    sum(data_02['整体成熟坏样本量']) / sum(data_02['整体成熟量'])) if sum(
            data_02['整体成熟坏样本量']) > 0 else np.nan
        overdue_minus = sum(data_03['整体成熟坏样本量']) / sum(data_03['整体成熟量']) - sum(
            data_03['整体成熟坏样本量'] - data_03['额外触碰成熟坏样本量']) / sum(
            data_03['整体成熟量'] - data_03['额外触碰成熟量']) if sum(
            data_03['整体成熟量'] - data_03['额外触碰成熟量']) > 0 else np.nan
        overdue_range = overdue_minus / (sum(data_03['整体成熟坏样本量']) / sum(data_03['整体成熟量'])) if sum(
            data_03['整体成熟坏样本量']) > 0 else np.nan
        text1 = "1.策略上线后通过率下降预估值 = 近3个月额外触碰量之和/近3个月申请量之和；策略上线后逾期率变化预估值 = （近n个有表现月逾期样本之和/近n个有表现月成熟样本之和）-（近n个有表现月置后触碰坏样本之和/近n个有表现月置后触碰成熟样本之和） ；备注：取整体逾期率大于0的近n个月计算策略上线后逾期率变化值，n默认取3，若不足3个月，有几个月计算几个月;"
        text2 = "2.策略上线后额外触碰Lift预估值 = (近n个有表现月额外触碰成熟坏样本量之和/近n个有表现月额外触碰成熟量之和)/(近n个有表现月整体成熟坏样本量之和/近n个有表现月整体成熟量之和)；备注：取额外触碰成熟量大于等于10的近n个月计算策略上线后额外触碰Lift预估值，n默认取3，若不足3个月，有几个月计算几个月;"
        if overdue_minus > 0:
            text3 = "3.策略上线后通过率预计下降：{:.2f}%，逾期率下降：{:.2f}%，逾期率下降幅度：{:.2f}%，额外触碰Lift预估值为：{:.2f}。".format(
                hit_rate * 100, overdue_minus * 100, overdue_range * 100, risk_double)
        else:
            text3 = "3.策略上线后通过率预计下降：{:.2f}%，逾期率上升：{:.2f}%，逾期率上升幅度：{:.2f}%，额外触碰Lift预估值为：{:.2f}。".format(
                hit_rate * 100, abs(overdue_minus) * 100, abs(overdue_range) * 100, risk_double)
    if 'Weekly' in sheet_name:
        week_num = str(len(data['申请周'].unique()))
        mean_obs = data['置前触碰率'].mean() * 100
        cv_rate = get_cv(data['置前触碰率'])
        if data['置前触碰率'].sum() == 0:
            cv_rate = 0
        info = cv_type(cv_rate)
        trend = get_trend(data, key='置前触碰率')
        text1 = "1.近" + week_num + "个申请周平均置前触碰率%.2f" % mean_obs + '%, ' + '置前触碰率波动幅度%.2f' % (
                    100 * cv_rate) + '%, ' + info + ';置前触碰率整体趋势：' + trend + "；"
        mean_obs = data['策略触碰率'].mean() * 100
        cv_rate = get_cv(data['策略触碰率'])
        if data['策略触碰率'].sum() == 0:
            cv_rate = 0
        info = cv_type(cv_rate)
        trend = get_trend(data, key='策略触碰率')
        text2 = "2.近" + week_num + "个申请周策略触碰率%.2f" % mean_obs + '%, ' + '策略触碰率波动幅度%.2f' % (
                    100 * cv_rate) + '%, ' + info + '; 策略触碰率整体趋势：' + trend + "；"
        mean_obs = data['额外触碰率'].mean() * 100
        cv_rate = get_cv(data['额外触碰率'])
        if data['额外触碰率'].sum() == 0:
            cv_rate = 0
        info = cv_type(cv_rate)
        trend = get_trend(data, key='额外触碰率')
        text3 = "3.近" + week_num + "个申请周额外触碰率%.2f" % mean_obs + '%, ' + '额外触碰率波动幅度%.2f' % (
                    100 * cv_rate) + '%, ' + info + '; 额外触碰率整体趋势：' + trend + "；"
    if 'Daily' in sheet_name:
        day_num = str(len(data['申请日'].unique()))
        mean_obs = data['置前触碰率'].mean() * 100
        cv_rate = get_cv(data['置前触碰率'])
        if data['置前触碰率'].sum() == 0:
            cv_rate = 0
        info = cv_type(cv_rate)
        trend = get_trend(data, key='置前触碰率')
        text1 = "1.近" + day_num + "个申请日平均置前触碰率%.2f" % mean_obs + '%, ' + '置前触碰率波动幅度%.2f' % (
                    100 * cv_rate) + '%, ' + info + ';置前触碰率整体趋势：' + trend + "；"
        mean_obs = data['策略触碰率'].mean() * 100
        cv_rate = get_cv(data['策略触碰率'])
        if data['策略触碰率'].sum() == 0:
            cv_rate = 0
        info = cv_type(cv_rate)
        trend = get_trend(data, key='策略触碰率')
        text2 = "2.近" + day_num + "个申请日策略触碰率%.2f" % mean_obs + '%, ' + '策略触碰率波动幅度%.2f' % (
                    100 * cv_rate) + '%, ' + info + '; 策略触碰率整体趋势：' + trend + "；"
        mean_obs = data['额外触碰率'].mean() * 100
        cv_rate = get_cv(data['额外触碰率'])
        if data['额外触碰率'].sum() == 0:
            cv_rate = 0
        info = cv_type(cv_rate)
        trend = get_trend(data, key='额外触碰率')
        text3 = "3.近" + day_num + "个申请日额外触碰率%.2f" % mean_obs + '%, ' + '额外触碰率波动幅度%.2f' % (
                    100 * cv_rate) + '%, ' + info + '; 额外触碰率整体趋势：' + trend + "；"
    ws.merge_range(offset + 1, offset, offset + 1, ncols, text1, body_text_left2)
    ws.merge_range(offset + 2, offset, offset + 2, ncols, text2, body_text_left2)
    ws.merge_range(offset + 3, offset, offset + 3, ncols, text3, body_text_left2)
    ws.set_row(offset + 4, 7)
    column = data.columns
    need_len = get_max_len(data=data, nrows=nrows, ncols=ncols, max_len=40)
    for i in range(len(need_len)):
        ws.set_column(i + 1, i + 1, need_len[i])
    data = data.replace(np.nan, '')
    data = data.replace(np.inf, 'Inf')
    for j in range(ncols):
        ws.write(offset + 5, j + 1, column[j], body_text_title)
    for i in range(nrows):
        for j in range(ncols):
            if '量' in column[j]:
                ws.conditional_format(offset + 6, j + 1, offset + 6 + nrows - 1, j + 1, condition_format_green_no)
            elif ('率' in column[j]) or ('占比' in column[j]):
                ws.conditional_format(offset + 6, j + 1, offset + 6 + nrows - 1, j + 1, condition_format_pink_no)
            elif 'Odds' in column[j] or 'Lift' in column[j] or '风险' in column[j]:
                ws.conditional_format(offset + 6, j + 1, offset + 6 + nrows - 1, j + 1, condition_format_red_no)
            elif '%' in column[j] or '比例' in column[j]:
                ws.conditional_format(offset + 6, j + 1, offset + 6 + nrows - 1, j + 1, condition_format_blue_no)
            value = data.iloc[i][j]
            if int(data.iloc[i, 0] % 2) == 1:
                if '%' in column[j] or 'rate' in column[j] or '占比' in column[j] or '率' in column[j] or '比例' in \
                        column[j]:
                    ws.write(i + offset + 6, j + 1, value, body_text_percent)
                else:
                    ws.write(i + offset + 6, j + 1, value, body_text_center)
            else:
                if '%' in column[j] or 'rate' in column[j] or '占比' in column[j] or '率' in column[j] or '比例' in \
                        column[j]:
                    ws.write(i + offset + 6, j + 1, value, body_text_percent2)
                else:
                    ws.write(i + offset + 6, j + 1, value, body_text_center2)
    ws.set_row(offset + 5 + nrows + 1, 7)
    ws.merge_range(offset + 5 + nrows + 2, offset, offset + 5 + nrows + 2, ncols, '2.规则效能', first_title)
    ws.set_row(offset + 5 + nrows + 3, 7)
    if '规则泛化' in sheet_name:
        add_combine_plot(wb=wb, ws=ws, column=column, label_x_start=offset + 5, x_start=offset + 5 + 1,
                         x_end=offset + 5 + 1 + nrows,
                         title='规则效能分析', x_label='申请月', y1_list=['额外触碰Lift', '额外触碰fpd15_Lift'],
                         y2_list=['置前触碰率', '策略触碰率', '重复触碰率', '额外触碰率', '置后触碰率'],
                         x_title='申请月', y1_title='额外触碰Lift', y2_title='规则触碰率', width=750, height=500,
                         if_combine=True,
                         chart1_type='column', chart2_type='line', chart_row=offset + 5 + nrows + 4, chart_col=1)
    if 'Weekly' in sheet_name:
        add_plot(wb=wb, ws=ws, column=column, label_x_start=offset + 5, x_start=offset + 5 + 1,
                 x_end=offset + 6 + nrows, title='规则效能分析', x_label='申请周',
                 y1_list=['置前触碰率', '策略触碰率', '重复触碰率', '额外触碰率', '置后触碰率'],
                 x_title='申请周', y1_title='规则触碰率', width=720, height=500, chart1_type='line',
                 chart_row=offset + 5 + nrows + 4, chart_col=1)
    if 'Daily' in sheet_name:
        add_plot(wb=wb, ws=ws, column=column, label_x_start=offset + 5, x_start=offset + 5 + 1,
                 x_end=offset + 5 + nrows, title='规则效能分析', x_label='申请日',
                 y1_list=['置前触碰率', '策略触碰率', '重复触碰率', '额外触碰率', '置后触碰率'],
                 x_title='申请日', y1_title='规则触碰率', width=720, height=500, chart1_type='line',
                 chart_row=offset + 5 + nrows + 4, chart_col=1)


def rule_combine_results_to_excel(path_rule, var, rules_dict01, base_lift, df_monthly, df_weekly, df_daily):
    path = f"{path_rule}{var}_single_rule_{str(datetime.datetime.now().strftime('%Y%m%d%H%M%S'))}.xlsx"
    wb = xlsxwriter.Workbook(path)
    description_output(wb=wb, sheet_name='0.说明', df1=rules_dict01, df2=word_desc, offset=1, base_lift=base_lift)
    if len(df_monthly[['样本类型', '目标字段']].drop_duplicates()) < 2:
        std_result_output_01(wb=wb, sheet_name='1.规则泛化', data=df_monthly, offset=1)
        std_result_output_01(wb=wb, sheet_name='2A.Weekly触碰模拟', data=df_weekly, offset=1)
        std_result_output_01(wb=wb, sheet_name='2B.Daily触碰模拟', data=df_daily, offset=1)
    else:
        std_result_output(wb=wb, sheet_name='1.规则泛化', data=df_monthly,
                          text='按月泛化分析，取触碰稳定且额外触碰Lift高的规则进行上线', offset=1)
        std_result_output(wb=wb, sheet_name='2A.Weekly触碰模拟', data=df_weekly,
                          text=f"近{len(df_weekly['申请周'].unique())}个完整的申请周（从周一到周日）规则触碰模拟分",
                          offset=1)
        std_result_output(wb=wb, sheet_name='2B.Daily触碰模拟', data=df_daily,
                          text = f"近{len(df_daily['申请日'].unique())}个申请日规则触碰模拟分析",
                          offset=1)
    wb.close()


def rule_combine_results_01_to_excel(path_rule, rule_name, rules_dict01, base_lift, df_monthly, df_weekly, df_daily):
    path = f"{path_rule}{rule_name}_{str(datetime.datetime.now().strftime('%Y%m%d%H%M%S'))}.xlsx"
    wb = xlsxwriter.Workbook(path)
    description_output(wb=wb, sheet_name='0.说明', df1=rules_dict01, df2=word_desc, offset=1, base_lift=base_lift)
    std_result_output_01(wb=wb, sheet_name='1.规则泛化', data=df_monthly, offset=1)
    std_result_output_01(wb=wb, sheet_name='2A.Weekly触碰模拟', data=df_weekly, offset=1)
    std_result_output_01(wb=wb, sheet_name='2B.Daily触碰模拟', data=df_daily, offset=1)
    wb.close()
