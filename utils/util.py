import markdown
import os
from datetime import datetime
from .logs import PROJECT_ROOT, get_cur_timestamp
from pathlib import Path

# 导出cur_timestamp函数
cur_timestamp = get_cur_timestamp


def sanitize_filename(filename: str) -> str:
    """
    清理文件名，移除不合法字符
    Args:
        filename: 原始文件名
    Returns:
        str: 清理后的文件名
    """
    # 移除或替换不合法字符
    illegal_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in illegal_chars:
        filename = filename.replace(char, '_')
    
    # 移除多余的空格和点
    filename = '_'.join(filename.split())
    filename = filename.strip('.')
    
    # 限制长度
    if len(filename) > 50:
        filename = filename[:50]
    
    return filename


def write_report_to_file(task_id: str, text: str, report_title: str = None) -> None:
    """
    写入报告到output目录，以报告题目加生成时间为文件名，保存为.md和.pdf格式
    Args:
        task_id: 任务ID
        text: 报告内容
        report_title: 报告标题
    """
    # 创建output目录
    path = Path(PROJECT_ROOT / "outputs/")
    path.mkdir(parents=True, exist_ok=True)
    
    # 生成文件名：报告题目_生成时间
    if report_title:
        # 使用报告标题作为文件名前缀
        sanitized_title = sanitize_filename(report_title)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{sanitized_title}_{timestamp}"
    else:
        # 回退到使用task_id
        filename = task_id
    
    filepath = path / filename
    
    # Convert text to UTF-8, replacing any problematic characters
    text_utf8 = text.encode('utf-8', errors='replace').decode('utf-8')
    
    # 保存Markdown文件
    md_filepath = f'{filepath}.md'
    with open(md_filepath, "w", encoding='utf-8') as file:
        file.write(text_utf8)
    
    # 保存HTML文件
    html = markdown.markdown(text_utf8)
    html_filepath = f'{filepath}.html'
    with open(html_filepath, 'w', encoding='utf-8') as file:
        file.write(html)
    
    # 尝试生成PDF文件
    try:
        pdf_filepath = f'{filepath}.pdf'
        generate_pdf_from_html(html, pdf_filepath)
    except Exception as e:
        print(f"⚠️  PDF生成失败: {e}")
        print(f"   已保存Markdown和HTML格式")
    
    return {
        'md_path': md_filepath,
        'html_path': html_filepath,
        'pdf_path': f'{filepath}.pdf'
    }


def generate_pdf_from_html(html_content: str, pdf_path: str) -> None:
    """
    从HTML内容生成PDF文件
    Args:
        html_content: HTML内容
        pdf_path: PDF文件路径
    """
    try:
        # 尝试使用weasyprint
        import weasyprint
        
        # 添加CSS样式以改善PDF显示
        css_style = """
        <style>
        body { 
            font-family: "Microsoft YaHei", "SimSun", Arial, sans-serif; 
            line-height: 1.6; 
            margin: 2cm;
        }
        h1, h2, h3, h4, h5, h6 { 
            color: #333; 
            margin-top: 1.5em; 
            margin-bottom: 0.8em;
        }
        p { 
            margin-bottom: 1em; 
            text-align: justify;
        }
        table { 
            border-collapse: collapse; 
            width: 100%; 
            margin: 1em 0;
        }
        th, td { 
            border: 1px solid #ddd; 
            padding: 8px; 
            text-align: left;
        }
        th { 
            background-color: #f5f5f5;
        }
        @page {
            margin: 2cm;
            @bottom-center {
                content: counter(page);
                font-size: 10pt;
            }
        }
        </style>
        """
        
        # 完整的HTML文档
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            {css_style}
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        # 生成PDF
        weasyprint.HTML(string=full_html).write_pdf(pdf_path)
        
    except ImportError:
        # 如果weasyprint不可用，尝试其他方法
        try:
            import pdfkit
            
            # 配置选项
            options = {
                'encoding': 'UTF-8',
                'page-size': 'A4',
                'margin-top': '2cm',
                'margin-right': '2cm',
                'margin-bottom': '2cm',
                'margin-left': '2cm',
                'encoding': 'UTF-8',
                'no-outline': None,
                'enable-local-file-access': None
            }
            
            # 完整的HTML文档
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <style>
                body {{ 
                    font-family: "Microsoft YaHei", "SimSun", Arial, sans-serif; 
                    line-height: 1.6; 
                    margin: 2cm;
                }}
                h1, h2, h3, h4, h5, h6 {{ 
                    color: #333; 
                    margin-top: 1.5em; 
                    margin-bottom: 0.8em;
                }}
                p {{ 
                    margin-bottom: 1em; 
                    text-align: justify;
                }}
                </style>
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """
            
            pdfkit.from_string(full_html, pdf_path, options=options)
            
        except ImportError:
            raise ImportError("需要安装weasyprint或pdfkit来生成PDF文件。请运行: pip install weasyprint 或 pip install pdfkit")
        except Exception as e:
            raise Exception(f"PDF生成失败: {e}")
    except Exception as e:
        raise Exception(f"PDF生成失败: {e}")