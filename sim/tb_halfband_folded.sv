`timescale 1ns/1ps
module tb_halfband_folded;
    parameter FOLD=4;
    reg clk=0;
    always #5 clk=~clk;
    reg rst=1,iv=0,ordy=0;
    wire ir,ov;
    reg signed [17:0] ii=0,iq=0;
    wire signed [17:0] oi,oq;
    halfband_folded #(.FOLD(FOLD)) dut(clk,rst,iv,ir,ii,iq,ov,ordy,oi,oq);
    localparam N=768;
    reg [35:0] src[0:N-1],ref_[0:N/2-1];
    integer t,in_pos=0,out_pos=0, wide=0, blocked=0;
    reg hold_src=0, hold_dst=0;
    reg [35:0] saved=0;
    string data,expected;
    initial begin
        if(!$value$plusargs("src=%s",data)||!$value$plusargs("gold=%s",expected))$fatal(1,"missing paths");
        $readmemh(data,src);$readmemh(expected,ref_);
        repeat(3)@(negedge clk); rst=0;
        for(t=0;t<12000;t=t+1)begin
            ordy=(t%167)>74;
            if(!hold_src)begin
                iv=in_pos<N&&(t%5!=2);
                if(iv){ii,iq}=src[in_pos];
            end
            @(posedge clk);
            if(hold_dst&&(ov!==1||{oi,oq}!==saved))$fatal(1,"halfband output changed under stall");
            hold_src=iv&&!ir;hold_dst=ov&&!ordy;
            if(hold_dst)begin saved={oi,oq};blocked=blocked+1;end
            if(iv&&ir)in_pos=in_pos+1;
            if(dut.advance&&dut.working &&
                 (dut.mac[0].used_lane.si[18]!=dut.mac[0].used_lane.si[17] ||
                  dut.mac[0].used_lane.sq[18]!=dut.mac[0].used_lane.sq[17]))wide=wide+1;
            if(ov&&ordy)begin
                if(out_pos>=N/2||{oi,oq}!==ref_[out_pos])$fatal(1,"halfband mismatch %0d got=%h",out_pos,{oi,oq});
                out_pos=out_pos+1;
            end
            @(negedge clk);
            if(out_pos==N/2&&in_pos==N)begin
                if(wide==0||blocked==0)$fatal(1,"did not exercise wide pre-add or stalls");
                iv=0;ordy=1;
                repeat(12)begin @(posedge clk);if(ov)$fatal(1,"extra halfband output");@(negedge clk);end
                $display("PASS fold=%0d exact_outputs=%0d wide_preadd_events=%0d stalled_outputs=%0d",FOLD,out_pos,wide,blocked);
                $finish;
            end
        end
        $fatal(1,"halfband timeout");
    end
endmodule
