# -*- coding: utf-8 -*-
"""生成 MGR:R 专有名词译名表 .xlsx(无依赖,手工组装 xlsx)。"""
import zipfile, os, re

OUT = r'D:\SteamLibrary\steamapps\common\METAL GEAR RISING REVENGEANCE\MGR汉化专有名词译名表.xlsx'

def esc(s):
    s = str(s)
    return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

def col_ref(i):
    s = ''
    i += 1
    while i:
        i, r = divmod(i-1, 26)
        s = chr(65+r) + s
    return s

def build_sheet(name, headers, rows, widths):
    # header row + data rows
    allrows = [headers] + rows
    xml = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>']
    xml.append('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">')
    # columns widths
    xml.append('<cols>')
    for i, w in enumerate(widths):
        xml.append('<col min="%d" max="%d" width="%.1f" customWidth="1"/>' % (i+1, i+1, w))
    xml.append('</cols>')
    xml.append('<sheetData>')
    for ri, row in enumerate(allrows, start=1):
        xml.append('<row r="%d">' % ri)
        for ci, val in enumerate(row):
            ref = '%s%d' % (col_ref(ci), ri)
            if ri == 1:
                xml.append('<c r="%s" t="inlineStr" s="1"><is><t>%s</t></is></c>' % (ref, esc(val)))
            else:
                xml.append('<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, esc(val)))
        xml.append('</row>')
    xml.append('</sheetData></worksheet>')
    return name, ''.join(xml)

def main():
    # Sheet 1: 译名表
    h1 = ['分类', '原文', '建议译名', '备选译名', '说明 / 理由', '✅ 你的决定(填这里)']
    rows1 = []
    def add(cat, src, rec, alt, note):
        rows1.append([cat, src, rec, alt, note, ''])
    # 角色
    add('角色', 'Raiden', '雷电', '雷登', '沿用《MGS2》官方译名;雷电=雷霆,本就是汉字名')
    add('角色', 'Jack the Ripper', '开膛手杰克', '', '雷电暗面人格绰号,意译')
    add('角色', 'Samuel "Jetstream Sam" Rodrigues', '塞缪尔·罗德里格斯', '', '本名音译;绰号见下')
    add('角色', 'Jetstream Sam', '急流·山姆', '山姆', '代号意译(jet stream=急流风),Sam音译')
    add('角色', 'Sundowner', '落日风', '桑德沃纳', '反派代号,本义"日落风"(四反派同属"风"主题)')
    add('角色', 'Monsoon', '季风', '蒙森', '本义"季风"')
    add('角色', 'Mistral', '密史脱拉风', '米斯特拉尔', '本义法国南部"密史脱拉风"')
    add('角色', 'Steven Armstrong', '史蒂文·阿姆斯特朗', '', '参议员,音译')
    add('角色', 'Blade Wolf / LQ-84i', '剑刃之狼', '刀狼', '义体狼,意译')
    add('角色', 'Boris Popov', '鲍里斯·波波夫', '', 'Maverick 指挥官,音译')
    add('角色', 'Kevin Washington', '凯文·华盛顿', '', 'Maverick 技术员,音译')
    add('角色', 'Courtney Collins', '考特妮·柯林斯', '', 'Maverick 通讯官,音译')
    add('角色', 'Doktor / Wilhelm Voigt', '沃伊特博士', '博士', 'Doktor 是德语"医生",角色自称,译"博士"最顺')
    add('角色', 'Sunny Emmerich', '桑妮·艾默里奇', '', 'Codec 客串,音译')
    add('角色', 'George', '乔治', '', 'R-01 阿布哈兹小男孩,音译')
    # 组织
    add('组织', 'Desperado Enforcement LLC', '亡命徒执法公司', '亡命之徒', '反派雇佣兵公司,意译')
    add('组织', 'World Marshal Inc.', '世界元帅公司', '世界治安官', '反派军工巨头,意译')
    add('组织', 'Maverick Security Consulting', '独行侠安保咨询', '特立独行安保', '雷电东家;Maverick 本义"特立独行/独行侠"')
    add('组织', 'Peace Sentinel', '和平哨兵', '和平哨卫', 'World Marshal 旗下 PMC,意译')
    add('组织', 'PMC / PMSC', '私人军事安保公司', '私人军事公司', '通用术语')
    # 地点
    add('地点', 'Abkhazia', '阿布哈兹', '', '')
    add('地点', 'Guadalajara', '瓜达拉哈拉', '', '')
    add('地点', 'Denver', '丹佛', '', '')
    add('地点', 'Colorado', '科罗拉多', '', '')
    add('地点', 'Pakistan', '巴基斯坦', '', '')
    # 术语
    add('术语', 'Metal Gear', '合金装备', '', '官方中文标题,不可动摇')
    add('术语', 'Zandatsu', '斩夺', '', '招牌技,"斩(Zan)+夺(Datsu)",MGS 系标准译法')
    add('术语', 'Blade Mode', '剑刃模式', '刀刃模式', '子弹时间切割')
    add('术语', 'Ripper Mode', '撕裂模式', '开膛手模式', '雷电暴走状态,呼应"开膛手"')
    add('术语', 'HF Blade', '高频刀', '高频震动刀', 'High-Frequency 振动刀')
    add('术语', 'Murasama', '村正', '', '山姆的刀,日本刀名,保留汉字')
    add('术语', 'Cyborg', '义体人', '改造人/生化人', '本作核心设定,建议现代赛博朋克感"义体人"')
    add('术语', 'Codec', '通讯', '保留 Codec', '无线通话界面')
    add('术语', 'Nanopaste', '纳米修复膏', '纳米膏', '回血道具')
    add('术语', 'BP', '战斗点数(BP)', '保留 BP', '升级货币')
    add('术语', 'FC', '燃料电池(FC)', '保留 FC', '能量槽')
    add('术语', 'Gekko', '月光', '', '沿用《MGS4》译名')
    add('术语', 'Dwarf Gekko', '矮月光', '小月光', '三足小机器人')
    add('术语', 'Metal Gear RAY', '合金装备 RAY', '', '前作机体')
    add('术语', 'Metal Gear EXCELSUS', '合金装备 EXCELSUS', '', '最终 Boss 机体')
    add('术语', 'UG / Unmanned Gear', '无人兵器', '', '通用术语')
    add('术语', 'VR Mission', '虚拟训练', 'VR 任务', '任务模式')
    add('术语', 'Slider', '滑翔者', '悬浮者', '飞行敌机')
    add('术语', 'Mastiff', '獒犬', '獒犬兵', '重装义体兵')

    # Sheet 2: 风格规范
    h2 = ['序号', '规范要点', '说明']
    rows2 = [
        ['1', '对话要"能念出来"', '小岛作品是电影感对白,避免书面腔/机翻直译腔;雷电的 Codec 吐槽保留冷幽默'],
        ['2', '军事术语精确', '军衔、装备、战术动作按现代军事中文规范译,不逐词硬翻'],
        ['3', '专名规则', '人名音译、有含义的代号意译;"合金装备/斩夺/雷电/月光"等官方译名一律沿用'],
        ['4', '保留语感标记', '语气词、省略号、打断(——)要还原,不丢失表演感'],
        ['5', '语气区分角色', '雷电冷酷自嘲、山姆玩世不恭、阿姆斯特朗政客式激昂、博士德国腔古板——可辨'],
    ]

    s1 = build_sheet('专有名词译名表', h1, rows1, [6, 26, 20, 16, 46, 20])
    s2 = build_sheet('翻译风格规范', h2, rows2, [6, 22, 60])

    ct = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>'''
    wb = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets><sheet name="%s" sheetId="1" r:id="rId1"/><sheet name="%s" sheetId="2" r:id="rId2"/></sheets>
</workbook>''' % (s1[0], s2[0])
    wbrels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''
    styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="1"><font><sz val="11"/><name val="Microsoft YaHei"/></font></fonts>
<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="2">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="0" fillId="1" borderId="0" xfId="0" applyFont="1"><font><b/><color rgb="FFFFFFFF"/></font></xf>
</cellXfs>
</styleSheet>'''

    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct)
        z.writestr('_rels/.rels', rels)
        z.writestr('xl/workbook.xml', wb)
        z.writestr('xl/_rels/workbook.xml.rels', wbrels)
        z.writestr('xl/styles.xml', styles)
        z.writestr('xl/worksheets/sheet1.xml', s1[1])
        z.writestr('xl/worksheets/sheet2.xml', s2[1])
    print('OK ->', OUT, os.path.getsize(OUT), 'bytes')

if __name__ == '__main__':
    main()
