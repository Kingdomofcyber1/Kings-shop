// Benchmark only: proves whether C++ WASM search is worth shipping. Current JS filters 1,308 rows instantly, so WASM is NOT in production bundle.
#include <algorithm>
#include <chrono>
#include <iostream>
#include <string>
#include <vector>
int main(){std::vector<std::string> rows;for(int i=0;i<1308;i++)rows.push_back("product chatgpt steam vpn "+std::to_string(i));auto t=std::chrono::steady_clock::now();size_t hits=0;for(int r=0;r<10000;r++)for(auto&s:rows)if(s.find("steam")!=std::string::npos)hits++;auto ms=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-t).count();std::cout<<"hits="<<hits<<" ms="<<ms<<"\n";}
