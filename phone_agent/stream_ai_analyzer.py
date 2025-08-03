"""
流式AI分析器基础模块
提供基础的流式分析和处理功能
"""


'''
主要职责：
提供基础的流式分析和处理功能
定义分析器基类 StreamAnalyzer 和多种具体分析器实现
包含以下分析器类型：
SimpleTextAnalyzer: 简单文本分析（词数、字符数统计）
KeywordAnalyzer: 关键词分析（检测重要词汇）
SentimentAnalyzer: 情感分析（正面、负面、中性情感识别）
MultiAnalyzer: 多分析器组合（综合多种分析结果）

核心功能：
流式数据处理和缓冲管理
实时文本分析和统计
提供分析结果的数据结构定义

'''

import asyncio
import time
from typing import AsyncGenerator, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


class AnalysisType(Enum):
    """分析类型"""
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"
    DATA = "data"
    UNKNOWN = "unknown"


@dataclass
class AnalysisResult:
    """分析结果"""
    content: str
    analysis_type: AnalysisType
    confidence: float
    metadata: Dict[str, Any]
    timestamp: float


class StreamAnalyzer:
    """流式分析器基类"""
    
    def __init__(self):
        self.buffer = ""
        self.buffer_size = 64
        self.is_processing = False
        
    async def process_stream(self, input_stream: AsyncGenerator[str, None]) -> AsyncGenerator[AnalysisResult, None]:
        """处理输入流"""
        self.is_processing = True
        
        try:
            async for chunk in input_stream:
                # 添加到缓冲区
                self.buffer += chunk
                
                # 当缓冲区达到指定大小时进行分析
                if len(self.buffer) >= self.buffer_size:
                    result = await self.analyze_chunk(self.buffer)
                    if result:
                        yield result
                    self.buffer = ""
                    
            # 处理剩余的缓冲区内容
            if self.buffer:
                result = await self.analyze_chunk(self.buffer)
                if result:
                    yield result
                    
        finally:
            self.is_processing = False
            
    async def analyze_chunk(self, chunk: str) -> Optional[AnalysisResult]:
        """分析数据块（子类实现）"""
        # 基础实现：简单返回内容
        if not chunk.strip():
            return None
            
        return AnalysisResult(
            content=chunk,
            analysis_type=AnalysisType.TEXT,
            confidence=1.0,
            metadata={
                "length": len(chunk),
                "processed": True
            },
            timestamp=time.time()
        )
        
    def set_buffer_size(self, size: int):
        """设置缓冲区大小"""
        self.buffer_size = size
        
    def get_buffer_size(self) -> int:
        """获取缓冲区大小"""
        return self.buffer_size
        
    def is_processing_stream(self) -> bool:
        """是否正在处理流"""
        return self.is_processing


class SimpleTextAnalyzer(StreamAnalyzer):
    """简单文本分析器"""
    
    def __init__(self):
        super().__init__()
        self.word_count = 0
        self.char_count = 0
        
    async def analyze_chunk(self, chunk: str) -> Optional[AnalysisResult]:
        """分析文本块"""
        if not chunk.strip():
            return None
            
        # 简单的文本分析
        words = chunk.split()
        self.word_count += len(words)
        self.char_count += len(chunk)
        
        # 计算置信度（基于文本长度）
        confidence = min(1.0, len(chunk) / 100.0)
        
        return AnalysisResult(
            content=chunk,
            analysis_type=AnalysisType.TEXT,
            confidence=confidence,
            metadata={
                "word_count": len(words),
                "char_count": len(chunk),
                "total_words": self.word_count,
                "total_chars": self.char_count,
                "average_word_length": self.char_count / max(1, self.word_count)
            },
            timestamp=time.time()
        )


class KeywordAnalyzer(StreamAnalyzer):
    """关键词分析器"""
    
    def __init__(self, keywords: list = None):
        super().__init__()
        self.keywords = keywords or ["重要", "紧急", "错误", "成功", "失败"]
        self.keyword_matches = {}
        
    async def analyze_chunk(self, chunk: str) -> Optional[AnalysisResult]:
        """分析关键词"""
        if not chunk.strip():
            return None
            
        # 查找关键词
        found_keywords = []
        for keyword in self.keywords:
            if keyword in chunk:
                found_keywords.append(keyword)
                self.keyword_matches[keyword] = self.keyword_matches.get(keyword, 0) + 1
                
        # 计算置信度
        confidence = len(found_keywords) / len(self.keywords) if self.keywords else 0.0
        
        return AnalysisResult(
            content=chunk,
            analysis_type=AnalysisType.TEXT,
            confidence=confidence,
            metadata={
                "found_keywords": found_keywords,
                "keyword_count": len(found_keywords),
                "total_keyword_matches": self.keyword_matches,
                "text_length": len(chunk)
            },
            timestamp=time.time()
        )


class SentimentAnalyzer(StreamAnalyzer):
    """情感分析器（简化版）"""
    
    def __init__(self):
        super().__init__()
        self.positive_words = ["好", "棒", "优秀", "成功", "喜欢", "爱", "开心", "快乐"]
        self.negative_words = ["坏", "差", "失败", "讨厌", "恨", "伤心", "难过", "痛苦"]
        self.neutral_words = ["一般", "普通", "正常", "还行", "可以"]
        
    async def analyze_chunk(self, chunk: str) -> Optional[AnalysisResult]:
        """分析情感"""
        if not chunk.strip():
            return None
            
        # 计算情感分数
        positive_count = sum(1 for word in self.positive_words if word in chunk)
        negative_count = sum(1 for word in self.negative_words if word in chunk)
        neutral_count = sum(1 for word in self.neutral_words if word in chunk)
        
        total_words = positive_count + negative_count + neutral_count
        
        if total_words == 0:
            sentiment = "neutral"
            confidence = 0.5
        else:
            if positive_count > negative_count:
                sentiment = "positive"
                confidence = positive_count / total_words
            elif negative_count > positive_count:
                sentiment = "negative"
                confidence = negative_count / total_words
            else:
                sentiment = "neutral"
                confidence = neutral_count / total_words
                
        return AnalysisResult(
            content=chunk,
            analysis_type=AnalysisType.TEXT,
            confidence=confidence,
            metadata={
                "sentiment": sentiment,
                "positive_count": positive_count,
                "negative_count": negative_count,
                "neutral_count": neutral_count,
                "total_sentiment_words": total_words
            },
            timestamp=time.time()
        )


class MultiAnalyzer(StreamAnalyzer):
    """多分析器组合"""
    
    def __init__(self, analyzers: list = None):
        super().__init__()
        self.analyzers = analyzers or [
            SimpleTextAnalyzer(),
            KeywordAnalyzer(),
            SentimentAnalyzer()
        ]
        
    async def analyze_chunk(self, chunk: str) -> Optional[AnalysisResult]:
        """使用多个分析器分析"""
        if not chunk.strip():
            return None
            
        # 收集所有分析结果
        all_metadata = {}
        total_confidence = 0.0
        
        for analyzer in self.analyzers:
            try:
                result = await analyzer.analyze_chunk(chunk)
                if result:
                    all_metadata.update(result.metadata)
                    total_confidence += result.confidence
            except Exception as e:
                all_metadata[f"error_{type(analyzer).__name__}"] = str(e)
                
        # 计算平均置信度
        avg_confidence = total_confidence / len(self.analyzers) if self.analyzers else 0.0
        
        return AnalysisResult(
            content=chunk,
            analysis_type=AnalysisType.TEXT,
            confidence=avg_confidence,
            metadata=all_metadata,
            timestamp=time.time()
        )


# 便捷函数 - 简化版本
def create_simple_analyzer() -> StreamAnalyzer:
    """创建简单分析器"""
    return SimpleTextAnalyzer()


def create_keyword_analyzer(keywords: list = None) -> StreamAnalyzer:
    """创建关键词分析器"""
    return KeywordAnalyzer(keywords)


def create_sentiment_analyzer() -> StreamAnalyzer:
    """创建情感分析器"""
    return SentimentAnalyzer()


def create_multi_analyzer(analyzers: list = None) -> StreamAnalyzer:
    """创建多分析器"""
    return MultiAnalyzer(analyzers)


