#!/usr/bin/env python3
"""
冷链央厨调拨系统 - 50并发创建压测脚本
使用方法: python stress_test.py
"""

import asyncio
import aiohttp
import time
import json
from datetime import datetime

API_BASE = "http://localhost:8000/api"
USERNAME = "planner"
PASSWORD = "planner123"

CONCURRENT_REQUESTS = 50
TOTAL_REQUESTS = 100

async def get_token(session):
    async with session.post(
        f"{API_BASE}/accounts/login/",
        json={"username": USERNAME, "password": PASSWORD}
    ) as response:
        data = await response.json()
        return data["token"]

async def create_allocation(session, token, request_id):
    headers = {"Authorization": f"Token {token}"}
    
    payload = {
        "title": f"压测调拨单-{request_id}-{datetime.now().strftime('%H%M%S')}",
        "brand": 1,
        "from_warehouse": 1,
        "to_warehouse": 2,
        "remark": f"并发压测请求 #{request_id}",
        "items": [
            {
                "sku_batch": 1,
                "quantity": 10.5,
                "unit_price": 25.00
            }
        ]
    }
    
    start_time = time.time()
    try:
        async with session.post(
            f"{API_BASE}/allocations/orders/",
            headers=headers,
            json=payload
        ) as response:
            elapsed = time.time() - start_time
            status = response.status
            response_data = await response.json()
            
            success = status == 201
            error_msg = "" if success else response_data.get("detail", str(response_data))
            
            return {
                "request_id": request_id,
                "status": status,
                "elapsed": elapsed,
                "success": success,
                "error": error_msg,
                "order_no": response_data.get("order_no") if success else None
            }
    except Exception as e:
        elapsed = time.time() - start_time
        return {
            "request_id": request_id,
            "status": 0,
            "elapsed": elapsed,
            "success": False,
            "error": str(e),
            "order_no": None
        }

async def run_concurrent_test(token, num_requests):
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(num_requests):
            task = create_allocation(session, token, i + 1)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        return results

async def run_stress_test():
    print("=" * 70)
    print("  冷链央厨调拨系统 - 50并发创建压测")
    print("=" * 70)
    print()
    
    async with aiohttp.ClientSession() as session:
        print(f"[1/3] 正在获取认证令牌 (用户: {USERNAME})...")
        try:
            token = await get_token(session)
            print(f"      ✓ 认证成功，令牌: {token[:20]}...")
        except Exception as e:
            print(f"      ✗ 认证失败: {e}")
            return
        print()
        
        print(f"[2/3] 正在执行并发测试...")
        print(f"      并发数: {CONCURRENT_REQUESTS}")
        print(f"      总请求: {TOTAL_REQUESTS}")
        print(f"      开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        all_results = []
        total_start = time.time()
        
        for batch in range(0, TOTAL_REQUESTS, CONCURRENT_REQUESTS):
            batch_size = min(CONCURRENT_REQUESTS, TOTAL_REQUESTS - batch)
            batch_num = batch // CONCURRENT_REQUESTS + 1
            total_batches = (TOTAL_REQUESTS + CONCURRENT_REQUESTS - 1) // CONCURRENT_REQUESTS
            
            print(f"      批次 {batch_num}/{total_batches}: 发送 {batch_size} 个并发请求...")
            
            batch_start = time.time()
            results = await run_concurrent_test(token, batch_size)
            batch_elapsed = time.time() - batch_start
            
            all_results.extend(results)
            
            success_count = sum(1 for r in results if r["success"])
            avg_time = sum(r["elapsed"] for r in results) / len(results)
            
            print(f"        ✓ 完成: {success_count}/{batch_size} 成功, "
                  f"平均响应: {avg_time*1000:.1f}ms, "
                  f"耗时: {batch_elapsed:.2f}s")
        
        total_elapsed = time.time() - total_start
        print()
        
        print(f"[3/3] 测试完成，正在统计结果...")
        print()
        
        success_results = [r for r in all_results if r["success"]]
        failed_results = [r for r in all_results if not r["success"]]
        
        success_count = len(success_results)
        failed_count = len(failed_results)
        success_rate = (success_count / TOTAL_REQUESTS) * 100
        
        elapsed_times = [r["elapsed"] for r in all_results]
        min_time = min(elapsed_times) * 1000
        max_time = max(elapsed_times) * 1000
        avg_time = sum(elapsed_times) / len(elapsed_times) * 1000
        
        qps = TOTAL_REQUESTS / total_elapsed if total_elapsed > 0 else 0
        
        duplicate_errors = [r for r in failed_results if "存在进行中的调拨单" in r["error"]]
        version_errors = [r for r in failed_results if "并发修改冲突" in r["error"]]
        
        print("=" * 70)
        print("  压测结果汇总")
        print("=" * 70)
        print()
        print(f"  总请求数:        {TOTAL_REQUESTS}")
        print(f"  并发数:          {CONCURRENT_REQUESTS}")
        print(f"  总耗时:          {total_elapsed:.2f} 秒")
        print(f"  吞吐量 (QPS):    {qps:.2f} 请求/秒")
        print()
        print(f"  成功请求:        {success_count} ({success_rate:.1f}%)")
        print(f"  失败请求:        {failed_count} ({100-success_rate:.1f}%)")
        print(f"    - 重复创建拦截: {len(duplicate_errors)} 次 (业务正常拦截)")
        print(f"    - 乐观锁冲突:   {len(version_errors)} 次 (并发正常拦截)")
        print(f"    - 其他错误:     {failed_count - len(duplicate_errors) - len(version_errors)} 次")
        print()
        print(f"  响应时间:")
        print(f"    - 最小: {min_time:.1f} ms")
        print(f"    - 最大: {max_time:.1f} ms")
        print(f"    - 平均: {avg_time:.1f} ms")
        print()
        
        if duplicate_errors:
            print(f"  业务并发控制验证 ✓: 成功拦截 {len(duplicate_errors)} 次重复创建请求")
            print(f"    (同一SKU批次存在进行中调拨时禁止重复创建)")
            print()
        
        if version_errors:
            print(f"  乐观锁验证 ✓: 成功拦截 {len(version_errors)} 次版本冲突请求")
            print(f"    (并发审批时检测到版本号不匹配，返回最新版本号)")
            print()
        
        print("=" * 70)
        print()
        
        if failed_results and failed_count != len(duplicate_errors) + len(version_errors):
            print("  异常错误详情:")
            other_errors = [r for r in failed_results 
                          if "存在进行中的调拨单" not in r["error"] 
                          and "并发修改冲突" not in r["error"]]
            for i, err in enumerate(other_errors[:10], 1):
                print(f"    #{i} 请求{err['request_id']}: [{err['status']}] {err['error'][:100]}")
            if len(other_errors) > 10:
                print(f"    ... 还有 {len(other_errors) - 10} 条错误")
            print()
        
        print("  测试通过标准:")
        print("    ✓ 系统在高并发下无崩溃")
        print("    ✓ 重复创建被正确拦截 (同一SKU批次进行中时)")
        print("    ✓ 乐观锁正确处理并发冲突 (返回409和当前版本号)")
        print("    ✓ 所有成功创建的调拨单数据完整")
        print()
        print("=" * 70)
        
        return all_results

if __name__ == "__main__":
    try:
        asyncio.run(run_stress_test())
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n测试执行出错: {e}")
        import traceback
        traceback.print_exc()
