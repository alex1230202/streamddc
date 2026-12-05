`timescale 1ns/1ps
module tb_ddc;
    parameter SHARED = 1;
    reg clk=0;
    always #5 clk=~clk;
    reg rst=1, iv=0, rr=0;
    wire ir,ov;
    reg signed [15:0] ii=0,iq=0;
    reg [31:0] step=0;
    wire signed [15:0] oi,oq;
    stream_ddc #(.SHARED(SHARED)) dut(clk,rst,iv,ir,ii,iq,step,ov,rr,oi,oq);
    localparam DEPTH=65536;
    reg [63:0] stimulus[0:DEPTH-1];
    reg [31:0] wanted[0:DEPTH/4-1];
    string src, gold, dump;
    integer n, nn, mode=0, cycle=0, ins=0, outs=0, first_in=-1,first_out=-1,last_out=-1, fh, txstalls=0, rxgaps=0;
    reg [31:0] rnd=32'h53ff_3452;
    reg holding=0, tx_accept=0, blocked=0;
    reg [31:0] frozen=0;
    integer k,max_cycles;
    function automatic [31:0] step_rng(input [31:0] current);
        reg [31:0] r;
        begin
            r=current^(current<<13);r=r^(r>>17);step_rng=r^(r<<5);
        end
    endfunction
    initial begin
        if(!$value$plusargs("n=%d",n) || n<4 || n>DEPTH)$fatal(1,"bad n");
        if(!$value$plusargs("src=%s",src) || !$value$plusargs("gold=%s",gold) || !$value$plusargs("dump=%s",dump))$fatal(1,"paths required");
        if($value$plusargs("mode=%d",mode)) begin end
        if($value$plusargs("seed=%d",rnd)) begin end
        nn=n/4;max_cycles=n*15+850;
        $readmemh(src,stimulus,0,n-1);$readmemh(gold,wanted,0,nn-1);
        fh=$fopen(dump,"w");if(fh==0)$fatal(1,"could not open output");
        repeat(3) @(negedge clk);
        if(mode==2)begin
            rst=0;
            // Dirty every state (including tuning and stalled output), then abort the epoch.
            repeat(63) begin
                @(negedge clk);iv=1;rr=0;ii=16'sh8123;iq=16'sh6abf;step=32'hdead4321;
            end
            @(negedge clk);rst=1;iv=0;rr=0;
            repeat(3)@(negedge clk);
            if(ov!==0)$fatal(1,"reset did not flush output");
        end
        rst=0;
        for(cycle=0;cycle<max_cycles;cycle=cycle+1) begin
            rnd=step_rng(rnd);
            rr=(mode==0)||(cycle%97>=27 && rnd[7:4]<12);
            if(mode==3&&cycle%677<413)rr=0;
            if(cycle>max_cycles-80) rr=1;
            if(!holding) begin
                iv=(ins<n)&&((mode==0)||rnd[3:0]<11);
                if(iv) {step,ii,iq}=stimulus[ins];
            end
            @(posedge clk);
            if(blocked && (ov!==1 || {oi,oq}!==frozen))$fatal(1,"changed stalled output at %0d",cycle);
            tx_accept=iv&&ir;
            if(iv&&!ir)txstalls=txstalls+1;
            if(!iv&&ins<n)rxgaps=rxgaps+1;
            if(tx_accept) begin
                if(ins==0)first_in=cycle;
                ins=ins+1;
            end
            if(ov&&rr) begin
                if(outs>=nn)$fatal(1,"unexpected extra output");
                if({oi,oq}!==wanted[outs])$fatal(1,"mismatch index=%0d got=%h want=%h input_count=%0d",outs,{oi,oq},wanted[outs],ins);
                if(outs==0)first_out=cycle;
                if(mode==0 && outs!=0 && cycle-last_out!=4)$fatal(1,"no-stall output interval");
                last_out=cycle;
                $fdisplay(fh,"%0d,%0d",$signed(oi),$signed(oq));
                outs=outs+1;
            end
            blocked=ov&&!rr;
            if(blocked)frozen={oi,oq};
            holding=iv&&!tx_accept;
            @(negedge clk);
            if(outs==nn&&ins==n)begin
                iv=0;rr=1;
                for(k=0;k<20;k=k+1) begin
                    @(posedge clk);
                    if(ov)$fatal(1,"unexpected additional output after drain");
                    @(negedge clk);
                end
                if(mode!=0&&(txstalls==0||rxgaps==0))$fatal(1,"stress not exercised");
                if(mode==0&&(txstalls!=0||rxgaps!=0))$fatal(1,"continuous input not accepted");
                $fclose(fh);
                $display("PASS in=%0d out=%0d latency=%0d cycles=%0d blocked_input=%0d source_gaps=%0d",n,outs,first_out-first_in,cycle+1,txstalls,rxgaps);
                $finish;
            end
        end
        $fatal(1,"timeout ins=%0d outs=%0d",ins,outs);
    end
endmodule
